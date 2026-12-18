# Set Q

A single Codex author agent wrote these fictional scenes, English and Chinese utterances, prior requests and intended decisions for this assignment. They are synthetic dialogue. The author used the task brief and the neutral round-two form checker, with no access during authoring to the project interpreter, example sets, evaluation results or other authors' drafts. The decisions here are the author's own judgments.

Each language has 32 opening turns and 12 replies per scene. The two languages were written independently. A local script assembled the catalog and rows, checked allowed pairs and literal names, and sorted each split by the form checker's signature. All 448 spoken lines are distinct across both splits and prior requests after NFKC normalization, case folding, and removal of punctuation and whitespace.

The fourth field on an opening turn holds an operation the player has already selected, when present. The fifth field on a reply gives its own preceding request. Each row of seeds.json records the operation and item from that request, in the same order as answers.json. Cases and answers append the intended decision, operation, item and group to the corresponding public row.

A preview requires one clear, allowed request in context. A correction uses the final request. Withdrawing the current request calls for cancellation. An instruction that still leaves a choice unresolved calls for clarification. Reports, questions seeking information and unrelated conversation have no requested action.

For spatial references, distance is measured from the assistant and player_distance from the player. Horizontal coordinates increase to the right. Greater alignment means closer to the center of the player's gaze.
