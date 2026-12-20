# Right and wrong skeletons (TypeScript and Go)

Use these skeletons as pattern references when auditing or refactoring control-plane code. Each section shows the wrong shape first, then the right one. The names (`instances`, `provider`, `store`) are generic; map them to the code under audit.

---

## Gate 1: Level-triggered reconcile, not edge-triggered callbacks

### TypeScript
```ts
// Wrong: edge-triggered. A lost event or a crash mid-flight leaves the instance stuck forever.
async function onWorkerDisconnected(id: string) {
  await store.markUnreachable(id);
  try {
    await provider.destroy(id);
    await createReplacement(id);
  } catch {}
}

// Right: level-triggered. Events only record facts; an idempotent reconcile converges the state.
async function onWorkerDisconnected(id: string) {
  await store.recordDisconnectedAt(id, clock.now());
  reconciler.enqueue(id);
}

async function reconcile(id: string) {
  const inst = await store.get(id);
  const now = clock.now();
  if (inst.state === "starting" && now - inst.stateEnteredAt > 3 * 60_000) return stepReplace(inst);
  if (inst.state === "ready" && !link.hasLiveConn(id, inst.gen) && now - inst.lastSeenAt > 45_000) {
    return store.markUnreachable(id, inst.gen);
  }
  if (inst.state === "unreachable" && now - inst.unreachableAt > 5 * 60_000) {
    return stepVerifiedDestroyAndReplace(inst);
  }
}
```

### Go
```go
// Wrong: edge-triggered
func (s *Svc) OnWorkerDisconnected(ctx context.Context, id string) {
	_ = s.store.MarkUnreachable(ctx, id)
	if err := s.provider.Destroy(ctx, id); err == nil {
		_ = s.createReplacement(ctx, id)
	}
}

// Right: level-triggered
func (s *Svc) OnWorkerDisconnected(ctx context.Context, id string) {
	_ = s.store.RecordDisconnectedAt(ctx, id, s.clock.Now())
	s.reconciler.Enqueue(id)
}

func (s *Svc) Reconcile(ctx context.Context, id string) error {
	inst, err := s.store.Get(ctx, id)
	if err != nil {
		return err
	}
	switch {
	case inst.State == StateStarting && s.clock.Since(inst.StateEnteredAt) > 3*time.Minute:
		return s.stepReplace(ctx, inst)
	case inst.State == StateReady && !s.link.HasLiveConn(id, inst.Gen) && s.clock.Since(inst.LastSeenAt) > 45*time.Second:
		return s.store.MarkUnreachable(ctx, id, inst.Gen)
	case inst.State == StateUnreachable && s.clock.Since(inst.UnreachableAt) > 5*time.Minute:
		return s.stepVerifiedDestroyAndReplace(ctx, inst)
	}
	return nil
}
```

---

## Gate 2: Explicit state machine and one transition gate

### TypeScript
```ts
// Wrong: bare strings and scattered updates that skip the invariants
await db.execute(`UPDATE instances SET state = 'ready' WHERE id = $1`, [id]);
await db.failOpenTasks("failed"); // does not match "TASK_STATE_FAILED"

// Right: a closed state union and one transition gate that checks edges and invariants
type InstanceState = "provisioning" | "ready" | "paused";
const ALLOWED: Record<InstanceState, readonly InstanceState[]> = {
  provisioning: ["ready", "paused"],
  ready: ["paused"],
  paused: ["provisioning"],
};

function transition(inst: Instance, to: InstanceState): Instance {
  if (!ALLOWED[inst.state].includes(to)) throw new Error(`illegal transition: ${inst.state} -> ${to}`);
  if (to === "ready" && (!inst.providerId || inst.registeredGen !== inst.gen)) {
    throw new Error("invariant violated: ready requires a provider id and a registration for the current generation");
  }
  return { ...inst, state: to };
}
```

### Go
```go
// Right: a strong State type and one Transition() gate
type State string
const (
	StateProvisioning State = "provisioning"
	StateReady        State = "ready"
	StatePaused       State = "paused"
)

var allowed = map[[2]State]bool{
	{StateProvisioning, StateReady}:  true,
	{StateProvisioning, StatePaused}: true,
	{StateReady, StatePaused}:        true,
}

func (inst *Instance) Transition(to State) error {
	if !allowed[[2]State{inst.State, to}] {
		return fmt.Errorf("illegal transition %s -> %s", inst.State, to)
	}
	if to == StateReady && (inst.ProviderID == "" || inst.RegisteredGen != inst.Gen) {
		return errors.New("invariant violated: ready requires a provider id and a registration for the current generation")
	}
	inst.State = to
	return nil
}
```

---

## Gate 3: Transactional outbox, three-state external calls, fencing

### TypeScript
```ts
// Wrong: notification outside the transaction, and a blind retry on an ambiguous failure
await store.markEnded(inst.id);
await notifier.send("job.ended", inst.id); // lost if the process crashes here
for (let i = 0; i < 3; i++) {
  try { await provider.create(inst.id); return; } catch {} // may create twice on a timeout
}

// Right: outbox in the same transaction, a three-state outcome, and a generation compare-and-set
async function finalize(id: string, gen: number, event: OutboxEvent) {
  await db.transaction(async (tx) => {
    await tx.markEndedCAS(id, gen);
    await tx.insertOutbox(event);
  });
}

type CreateOutcome =
  | { kind: "done"; providerId: string }
  | { kind: "not_started"; reason: string } // safe to retry
  | { kind: "unknown"; reason: string };    // never retry blindly; reconcile or hold

async function stepCreate(inst: Instance) {
  const outcome = await provider.create(inst.id, inst.gen);
  switch (outcome.kind) {
    case "done":        return store.attachProviderCAS(inst.id, inst.gen, outcome.providerId);
    case "not_started": return store.scheduleRetryCAS(inst.id, inst.gen);
    case "unknown":     return store.markUnknownCAS(inst.id, inst.gen);
  }
}
```

### Go
```go
// Right: outbox in the same transaction, a three-state outcome, and a generation compare-and-set
func (s *Svc) Finalize(ctx context.Context, id string, gen int64, ev Event) error {
	return s.db.InTx(ctx, func(tx Tx) error {
		if err := tx.MarkEndedCAS(id, gen); err != nil {
			return err
		}
		return tx.InsertOutbox(ev)
	})
}

type Outcome int
const (
	OutcomeDone Outcome = iota
	OutcomeNotStarted
	OutcomeUnknown
)

func (s *Svc) StepCreate(ctx context.Context, inst Instance) error {
	res, outcome := s.provider.Create(ctx, inst.ID, inst.Gen)
	switch outcome {
	case OutcomeDone:
		return s.store.AttachProviderCAS(ctx, inst.ID, inst.Gen, res.ProviderID)
	case OutcomeNotStarted:
		return s.store.ScheduleRetryCAS(ctx, inst.ID, inst.Gen)
	case OutcomeUnknown:
		return s.store.MarkUnknownCAS(ctx, inst.ID, inst.Gen)
	}
	return nil
}
```

---

## Gate 4: Bulkheads and an independent cleanup budget

### TypeScript
```ts
// Wrong: network I/O inside a transaction, one shared pool, and cleanup on an aborted signal
await db.transaction(async (tx) => {
  const image = await provider.resolveImage(); // holds a database connection across the network call
  return tx.upsertRuntime(id, image);
});
const sharedQueue = new PQueue({ concurrency: 8 });
// catch (err) { await store.markFailed(id, { signal: reqSignal }); } // silently fails once the request timed out

// Right: external I/O outside any transaction, separate hot and slow pools, and an independent cleanup budget
async function ensureRuntime(id: string, reqSignal: AbortSignal) {
  const existing = await store.findRuntime(id);
  if (existing) return existing;
  try {
    const image = await provider.resolveImage({ signal: reqSignal }); // outside the transaction
    return await store.createRuntimeIfAbsent(id, image);
  } catch (err) {
    // Detach from the expired reqSignal with a short budget of its own,
    // and never let a failed cleanup write hide the original error.
    try {
      await store.recordFailure(id, err, { signal: AbortSignal.timeout(5_000) });
    } catch (cleanupErr) {
      logger.error({ id, err, cleanupErr }, "failed to persist failure state");
    }
    throw err;
  }
}

class Reaper {
  readonly fastPool = new PQueue({ concurrency: 4 }); // lease heartbeats, liveness checks
  readonly slowPool = new PQueue({ concurrency: 4 }); // upgrades, destroys
}
```

### Go
```go
// Right: external I/O outside any transaction, separate hot and slow pools, and an independent cleanup budget
func (s *Svc) Ensure(ctx context.Context, id string) error {
	if _, ok := s.store.FindRuntime(ctx, id); ok {
		return nil
	}
	image, err := s.provider.ResolveImage(ctx) // outside the transaction
	if err != nil {
		// Detach from a cancelled or timed-out parent ctx so the failure state persists,
		// and join any cleanup error instead of swallowing it.
		cleanupCtx, cancel := context.WithTimeout(context.WithoutCancel(ctx), 5*time.Second)
		defer cancel()
		if cleanupErr := s.store.RecordFailure(cleanupCtx, id, err); cleanupErr != nil {
			return errors.Join(err, fmt.Errorf("record failure: %w", cleanupErr))
		}
		return err
	}
	return s.store.CreateRuntimeIfAbsent(ctx, id, image)
}

type Reaper struct {
	fastPool *WorkerPool // lease heartbeats, liveness checks
	slowPool *WorkerPool // upgrades, destroys
}
```

---

## Gate 5: Fault-injection invariant tests

### TypeScript
```ts
// Wrong: a happy-path mock only
test("upgrade", async () => {
  await expect(new Svc(okProvider, okStore).runUpgrade("inst-1")).resolves.toBeUndefined();
});

// Right: table-driven fault injection, repeated reconcile, and global invariant assertions
type Fault = "provider_create_timeout" | "registration_before_create_response" | "outbox_commit_fail";

test.each<Fault>([
  "provider_create_timeout",
  "registration_before_create_response",
  "outbox_commit_fail",
])("invariants hold under fault: %s", async (fault) => {
  const env = await createSimEnv({ realDatabase: true, fakeClock: true, fault });
  await env.triggerStart("inst-1");
  for (let i = 0; i < 10; i++) {
    env.clock.advance(60_000);
    await env.svc.reconcile("inst-1").catch(() => {});
  }
  await env.assertAtMostOneLiveGeneration("inst-1");
  await env.assertTerminalStateHasOutboxEvent("inst-1");
  await env.assertNoReadyWithoutProviderId("inst-1");
});
```

### Go
```go
// Right: table-driven fault injection, repeated reconcile, and global invariant assertions
func TestLifecycleInvariantsUnderFaults(t *testing.T) {
	for _, fault := range []Fault{FaultCreateTimeout, FaultRegistrationBeforeCreateResponse, FaultOutboxCommitFail} {
		t.Run(string(fault), func(t *testing.T) {
			env := NewSimEnv(t, WithRealDatabase(), WithFakeClock(), WithFault(fault))
			env.TriggerStart("inst-1")
			for range 10 {
				env.Clock.Advance(time.Minute)
				_ = env.Svc.Reconcile(ctx, "inst-1")
			}
			env.AssertAtMostOneLiveGeneration("inst-1")
			env.AssertTerminalStateHasOutboxEvent("inst-1")
			env.AssertNoReadyWithoutProviderID("inst-1")
		})
	}
}
```
