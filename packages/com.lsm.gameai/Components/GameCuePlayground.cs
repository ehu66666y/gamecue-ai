using UnityEngine;

namespace LSM.GameAI.Unity
{
    /// <summary>Opt-in test rig only. No game object is mutated until Confirm succeeds.</summary>
    [RequireComponent(typeof(GameCueCompanion)), AddComponentMenu("GameCue AI/Playground")]
    public sealed class GameCuePlayground : MonoBehaviour
    {
        public GameCueCompanion companion;
        public GameObject warmth;
        internal GameCuePerceptionPlayground Shelter { get; set; }
        [HideInInspector] public Renderer[] surfaces;
        [HideInInspector] public Color[] colors;
        string line = "Red, wait, switch to blue";
        string message = "";
        static readonly string[] English = { "Standard", "Scoped", "Grounded", "Scene" };
        static readonly string[] Chinese = { "标准", "分句判断", "意图与现场", "场景理解" };
        readonly ConfirmationPress confirmPress = new ConfirmationPress();
        int confirmControl;
        Vector2 scroll;
        Vector3 home, redStart, blueStart;

        void Start()
        {
            if (companion == null) companion = GetComponent<GameCueCompanion>();
            if (companion.red == null || companion.blue == null || companion.player == null)
            {
                Debug.LogWarning("Assign the player and both umbrella markers before using the GameCue playground.", this);
                enabled = false;
                return;
            }
            // Property blocks are not serialized with a saved scene.
            if (surfaces != null && colors != null && surfaces.Length == colors.Length)
            {
                var block = new MaterialPropertyBlock();
                for (int i = 0; i < colors.Length; i++)
                {
                    if (surfaces[i] == null) continue;
                    surfaces[i].GetPropertyBlock(block);
                    block.SetColor("_Color", colors[i]);
                    block.SetColor("_BaseColor", colors[i]);
                    surfaces[i].SetPropertyBlock(block);
                }
            }
            home = companion.transform.position;
            redStart = companion.red.position;
            blueStart = companion.blue.position;
            if (companion.chinese) line = "红色，等等，换成蓝的";
        }

        public void ResetRoom()
        {
            if (!Application.isPlaying || companion == null || companion.red == null || companion.blue == null) return;
            confirmPress.Cancel();
            companion.Stop();
            companion.transform.position = home;
            companion.red.position = redStart;
            companion.blue.position = blueStart;
            if (warmth != null) warmth.SetActive(false);
            companion.Prepare();
            message = "";
        }

        public bool Apply(ScopedTurn ticket)
        {
            if (!Application.isPlaying || companion == null || !companion.Confirm(ticket)) return false;
            return companion.Complete(ticket, action =>
            {
                Transform target = companion.Resolve(action.Target.Id);
                if (target == null) return false;
                if (action.Verb == "bring" && companion.player != null)
                {
                    Vector3 slot = companion.player.position + Vector3.up * 1.35f;
                    target.position = slot;
                    return target.position == slot;
                }
                if (action.Verb == "visit")
                {
                    var position = companion.transform.position;
                    position.x = target.position.x;
                    companion.transform.position = position;
                    return companion.transform.position == position;
                }
                if (action.Verb != "light" || warmth == null) return false;
                warmth.SetActive(true);
                return warmth.activeInHierarchy;
            });
        }

        void OnDisable() => confirmPress.Cancel();

        void OnApplicationFocus(bool focused)
        {
            if (!focused) confirmPress.Cancel();
        }

        void ConfirmButton(ScopedTurn displayed, bool zh)
        {
            var caption = new GUIContent(zh ? "确认" : "Confirm");
            var rect = GUILayoutUtility.GetRect(caption, GUI.skin.button, GUILayout.ExpandWidth(true));
            var input = Event.current;
            bool down = input.type == EventType.MouseDown && input.button == 0 && rect.Contains(input.mousePosition);
            bool up = input.rawType == EventType.MouseUp && input.button == 0;
            bool interrupted = input.rawType == EventType.Ignore;
            bool wasEnabled = GUI.enabled;
            bool canPress = wasEnabled && displayed?.CanConfirm == true;
            bool clicked;
            GUI.enabled = canPress;
            try { clicked = GUI.Button(rect, caption); }
            finally { GUI.enabled = wasEnabled; }
            if (down && canPress && input.type == EventType.Used && GUIUtility.hotControl != 0)
            {
                confirmControl = GUIUtility.hotControl;
                confirmPress.Begin(displayed);
            }
            if (!up && !interrupted) return;
            // A cancellation may have disabled the button while it owned the mouse.
            if (confirmControl != 0 && GUIUtility.hotControl == confirmControl) GUIUtility.hotControl = 0;
            confirmControl = 0;
            var original = confirmPress.Release(companion.Current);
            if (up && clicked && canPress && original != null) Apply(original);
        }

        void OnGUI()
        {
            if (companion == null || (Shelter != null && Shelter.Showing)) return;
            bool zh = companion.chinese;
            if (Event.current.type == EventType.KeyDown && Event.current.keyCode == KeyCode.Escape)
            {
                confirmPress.Cancel();
                companion.Stop();
                message = zh ? "已停下" : "Stopped";
                Event.current.Use();
            }
            float width = Mathf.Min(690, Screen.width - 20);
            GUILayout.BeginArea(new Rect(10, 10, width, Mathf.Min(270, Screen.height - 20)), GUI.skin.box);
            scroll = GUILayout.BeginScrollView(scroll);
            GUILayout.BeginHorizontal();
            GUILayout.Label("GAMECUE    /    " + companion.Status);
            if (Shelter != null && GUILayout.Button(zh ? "去雨亭" : "Rain Shelter"))
            {
                GUI.FocusControl(null);
                confirmPress.Cancel();
                companion.Stop();
                Shelter.ReturnFromHouse();
            }
            if (GUILayout.Button(zh ? "重置" : "Reset")) ResetRoom();
            if (GUILayout.Button(zh ? "EN" : "中文"))
            {
                companion.chinese = !zh;
                companion.Prepare();
                message = "";
            }
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            var policy = (TurnPolicy)GUILayout.Toolbar((int)companion.Policy, zh ? Chinese : English);
            bool wet = GUILayout.Toggle(companion.wetWood, zh ? "柴是湿的" : "Wet wood");
            bool locked = GUILayout.Toggle(companion.redLocked, zh ? "红伞锁住" : "Red locked");
            if (policy != companion.Policy || wet != companion.wetWood || locked != companion.redLocked)
            {
                confirmPress.Cancel();
                companion.Policy = policy;
                companion.wetWood = wet;
                companion.redLocked = locked;
                companion.Prepare();
                message = "";
            }
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            Preset(zh ? "改口" : "Correct", zh ? "红色，等等，换成蓝的" : "Red, wait, switch to blue");
            Preset(zh ? "离你近" : "Near you", zh ? "给我离你近的那把" : "Bring the one closest to you");
            Preset(zh ? "省力" : "Easiest", zh ? "拿最顺手的那把" : "Easiest to reach");
            Preset(zh ? "炉子" : "Stove", zh ? "生火" : "Light the stove");
            Preset(zh ? "门口" : "Door", zh ? "走到门口" : "Walk to the door");
            Preset(zh ? "闲聊" : "Chat", zh ? "讲个笑话" : "Tell me a joke");
            Preset(zh ? "撤回" : "Cancel", zh ? "算了，我自己来" : "Never mind, I'll manage.");
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            var edited = GUILayout.TextField(line, 256, GUILayout.ExpandWidth(true));
            if (line != edited && companion.RequiresFreshConfirmation &&
                (companion.Current?.CanConfirm == true || companion.Current?.Route == "pending" ||
                 companion.Current?.Route == "running"))
            {
                confirmPress.Cancel();
                companion.Stop();
                message = zh ? "已停下。写好后再问我。" : "Stopped. Ask again when ready.";
            }
            line = edited;
            if (GUILayout.Button(zh ? "询问" : "Ask")) { message = ""; companion.Submit(line); }
            GUILayout.EndHorizontal();
            var turn = companion.Current;
            GUILayout.Label(turn == null ? message : Describe(turn, zh));
            GUILayout.Label(turn == null ? "" : $"{turn.Route}   {turn.Verb}   {turn.TargetId}   /   {turn.Reason}   {turn.ElapsedMs:F2} ms");
            GUILayout.BeginHorizontal();
            ConfirmButton(turn, zh);
            if (GUILayout.Button(zh ? "停下   Esc" : "Stop   Esc"))
            {
                companion.Stop();
                message = zh ? "已停下" : "Stopped";
            }
            GUILayout.EndHorizontal();
            GUILayout.EndScrollView();
            GUILayout.EndArea();
        }

        static string Describe(ScopedTurn turn, bool zh)
        {
            if (!string.IsNullOrEmpty(turn.Text)) return turn.Text;
            if (turn.CanConfirm)
            {
                switch (turn.TargetId)
                {
                    case "red": return zh ? "把红伞拿给你吗？" : "Bring you the red umbrella?";
                    case "blue": return zh ? "把蓝伞拿给你吗？" : "Bring you the blue umbrella?";
                    case "door": return zh ? "要我走到门口吗？" : "Walk over to the door?";
                    case "stove": return zh ? "要我试着点炉子吗？" : "Try lighting the stove?";
                }
            }
            switch (turn.Reason)
            {
                case "offer": return zh ? "要哪把伞？也可以聊几句。" : "Which umbrella? We can chat, too.";
                case "locked": return zh ? "红伞锁住了。" : "The red umbrella is locked.";
                case "wet": return zh ? "柴湿了，点不着。" : "The wood is too wet to light.";
                case "unsupported_verb": return zh ? "这个动作我做不了。" : "I can't do that here.";
            }
            switch (turn.Route)
            {
                case "cancel": return zh ? "好，停下了。" : "Okay, I've stopped.";
                case "succeeded": return zh ? "好了。" : "Done.";
                case "pending": return zh ? "让我看看。" : "Let me check.";
                case "stale": return zh ? "刚才的预览已失效，请再选一次。" : "That preview expired. Please choose again.";
                case "none": return zh ? "嗯，我在听。" : "I'm listening.";
                default: return zh ? "你想让我做什么？" : "What would you like me to do?";
            }
        }

        void Preset(string label, string text)
        {
            if (!GUILayout.Button(label)) return;
            line = text;
            message = "";
            if (!companion.RequiresFreshConfirmation) companion.Prepare();
            companion.Submit(line);
        }
    }
}
