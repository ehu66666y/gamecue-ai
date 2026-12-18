# Highlight a choice without acting on it

[简体中文](README.zh-CN.md) · [Reference frames](../DevKit/reference/README.md) · [C#](ReferenceAdvice.cs) · [Godot](reference_advice.gd)

“Hand me the one nearest to it.” If the reference might be a table or a bench, show both now. An optional reviewer can highlight one row later. **Only a player choice can advance the question.** The menu remains usable without a model.

1. In a working copy, compile `ReferenceAdvice.cs` in the same assembly as `DevKit/CSharp/Runtime` (also for Unity), or place `reference_advice.gd` beside `reference_port.gd` in the Godot add-on. Use this kit's matching revision. Reserve one reader per actor.
2. Create the wrapper on the game thread with the reader, observations, guard and apply-and-verify callbacks. Review is disabled unless the last constructor argument is true. Call `Ask` / `ask` and bind the **exact** question object to the menu. Keep one monotonic simulation clock, including inside callbacks.
3. For an eligible question with two to eight options, supply a redacted line and a distinct, public label for each ID to `BeginReview` / `begin_review`. Hidden observations, save data and player identifiers stay out. A local voting panel can use `DecideAsync` / `decide`. A separately authorized transport can use `QueryAsync` / `query`. Never wait for inference in a frame callback. Cancellation handlers must return immediately.
4. While that question is visible, poll `Expire` / `expire` every tick, including after a reply and even if no review started. A timeout retires the review alone. Dismiss this menu if the pending object changes. Pass the exact completed request and result to `Finish` / `finish` on the game thread. A nonnegative index highlights a row on that same question only. Clear the highlight on −1.
5. On player input, call `Select` / `select` with the displayed question, ID and current tick. A follow-up gets its own menu. Require a separate confirmation for the preview and verify arrival before settlement. Call `Stop` / `stop` immediately on withdrawal, takeover, edits or unload. Never transfer an old reply to a new question.

[Host examples and offline tests](https://github.com/ehu66666y/gamecue-ai/tree/main/next/advice) · [Back to Developer](../README.md)
