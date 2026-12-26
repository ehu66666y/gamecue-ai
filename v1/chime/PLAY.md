# Lantern Lane · The Third Chime

GameCue AI @VERSION@ · @EDITION@ · Windows x64

The visitor shook the silver bell twice. Behind the counter, Ling heard a third ring.

Extract the whole folder and open **ThirdChime.exe**. No engine installation, account or internet connection is needed. Press **M** for English. The story uses text and character motion without recorded dialogue.

## Try three things at the counter

1. Press **Space** and watch Ling's right hand as she stresses a word. The ledger records outcomes confirmed on screen. In the Story edition, wait for the CPU model to finish opening. It can choose stillness.
2. For a direct motion test, use **F2** in the Story edition to switch to local habits. Press **R**, then **1**. After the line ends, press **H** to occupy her hand and **1** again. Speech continues. Press **4** to see a small nod while both hands remain still. **H** frees the hand.
3. Press **S** to save. Close the game, open it again and press **L** to restore the line and ledger. Ling starts at rest. Press Space to continue.

| Input | Action |
|---|---|
| Space or Next | Start or read the next line |
| 1–5 or a line in the ledger | Jump to that line |
| Esc | Interrupt speech, cancel pending advice and clear the pose |
| H or the note below the ledger | Occupy or free the hand. Occupying it mid-lift stops the pose |
| M | Switch between Chinese and English |
| S / L / R | Save, load or clear the current session. R keeps the disk save |
| F2 or the sign above the counter | Story edition only. End the line and switch between local habits and CPU review while preserving history |

**Local** uses the habit and motion models without a background process. **Story** includes the complete GameCueStory folder and starts in CPU review mode. The reviewer only votes on a proposed gesture. Dialogue continues if the reviewer is unavailable, late or votes for stillness. When switched to local mode the reviewer stays idle until needed. It closes with the game.

You can extract the full Story folder into a directory with spaces or Chinese characters. Keep `GameCueStory` next to the player. If the reviewer is unavailable, **F2** switches to local habits. The player keeps speaking and waits for you to choose. It never copies the model or changes your system language.

Each edition keeps a separate slot in `%APPDATA%\GameCueAI\ThirdChime-v1\@EDITION@\ling.gchs`. S replaces the current valid save. Failed loads leave the live ledger intact. Recent actions and cooldowns affect repetitions.

This Windows build is unsigned. Obtain the archive from a trusted release page and verify its SHA-256. Credits and licenses are in `licenses`. The Story edition includes additional notices in `GameCueStory/Licenses`.
