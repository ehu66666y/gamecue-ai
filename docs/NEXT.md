# From a change of mind to a partially observed world

[简体中文](NEXT.zh-CN.md) · [Earlier releases](INTERACTION-ROADMAP.md) · [Verification](VERIFICATION.md) · [Embodied AI and future adapters](EMBODIED.md)

The release tags and the verification record distinguish shipped behavior from plans. The unit of work is a companion turn. The game observes its surroundings, interprets input, may ask for a second opinion, and owns every change to the world.

| Milestone | First experience in the editor | What must be measured |
| --- | --- | --- |
| **0.7 · Interruptible conversation** | Ask for one of two objects, change your mind, switch targets and try to confirm the original proposal. Compare two layouts with the colors swapped. | Exact intent and target, recall of withdrawals, incorrect previews, use of a stale ticket, movement and inventory effects. Record cold start and P50, P95 and P99 separately. |
| **0.8 · Limited perception and optional review** | Hide one object behind an obstacle. Let the companion hear a weak cue, look again and reconcile an uncertain request. Select a model on the same machine, a private server or a hosted model. | Occluded and stale objects never become actionable. Separate engine checks from provider timing. Measure timeouts, late or invalid replies, cancellations, corrections that help and corrections that hurt. |
| **0.9 · Cooperative simulation** | Two companions see different parts of a room and exchange evidence. Switch a target while both try to help. Save, reload and replay what each character actually knew. | Check knowledge isolation, evidence age and provenance, duplicate claims and divergent replays. Profile frame budgets as the number of agents grows. |

## 0.7 · What shipped

Keep the standard path compatible. Provide opt-in preview policies with a real confirmation ticket in both engines. A withdrawal or replacement revokes old authority. A safety check and the accuracy score answer different questions. Keep the first measurement even if it misses the target. Ship raw synthetic inputs and results separately from developer training material.

## 0.8 · Partial observation and review

Start with [Rain Shelter in Godot](LOOKOUT.md) or [Unity](UNITY_RAIN_SHELTER.md). The [integration guide](COORDINATION.md) and [review Skill](../skills/gamecue-review/SKILL.md) cover optional broker connections. [Check the results](TESTING.md#edge) before turning on a reviewer. Fewer false previews came at the cost of missed actions. The 95% transfer goal remains open.

1. Capture perception on the game thread. Filter by sight, field of view, range, obstruction and current access rights. Weak sounds may have a coarse direction. A stale sighting can suggest where to look. Neither grants object access.
2. Provide an editor example with a known occluder and a moving or disappearing target. Require only local files for the first run. Explain which ray mask, scene identity and time source the host must supply.
3. Use one adjudication contract for the small model and a stronger reviewer. Supply a bounded list of authorized opaque options. Apply a suggestion only after rechecking the request, scene and deadline. A response can suggest a new preview, ask for clarification or abstain. It cannot authorize an effect.
4. Keep review disabled initially. Run compatible GGUF weights directly on the host, call a model on a private network, or explicitly enable a hosted endpoint behind a trusted broker. Keep provider credentials out of exported games. Any network transmission of player text needs the host's consent policy.
5. Ship the review Skill with an example, a strict return format, failure cases and an offline probe. Track whether each verdict was useful using a paired replay. An unreachable provider must never stall cancellation.

Test recommendations in games, digital twins and authorized offline observation traces. Keep perception, decisions and evaluation distinct to leave room for simulation and embodied adapter branches. Hardware actuation, broad platform parity and the behavior of untested models require separate validation.

## 0.9 priorities

Start with evidence provenance and an actor-scoped event journal. Add claims and arbitration before sharing observations. A rumor may prompt a look, never a direct object binding. Persist only bounded, versioned game facts the host explicitly chose. Keep transcripts, private keys and in-flight approvals out of the save. Prototype stepped scheduling and interest management on top of that foundation. Show the timing distribution, stale-state errors and the cost of re-observing a scene.

The design draws on [Unreal AI Perception](https://dev.epicgames.com/documentation/en-us/unreal-engine/ai-perception-in-unreal-engine) and [Godot physics ray queries](https://docs.godotengine.org/en/stable/tutorials/physics/ray-casting.html). For hosted providers the adapter targets the [Chat Completions contract](https://platform.openai.com/docs/api-reference/chat/create) and validates structured replies locally even when a provider offers [constrained output](https://platform.openai.com/docs/guides/structured-outputs).
