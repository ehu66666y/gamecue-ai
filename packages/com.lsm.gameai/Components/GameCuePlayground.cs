using UnityEngine;

namespace LSM.GameAI.Unity
{
    /// <summary>Opt-in test rig only. No game object is mutated until Confirm succeeds.</summary>
    [RequireComponent(typeof(GameCueCompanion)), AddComponentMenu("GameCue AI/Playground")]
    public sealed class GameCuePlayground : MonoBehaviour
    {
        public GameCueCompanion companion;
        public GameObject warmth;
        [HideInInspector] public Renderer[] surfaces;
        [HideInInspector] public Color[] colors;
        string line = "Red, wait, switch to blue";
        string message = "";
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
        }

        public void ResetRoom()
        {
            if (!Application.isPlaying || companion == null || companion.red == null || companion.blue == null) return;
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

        void OnGUI()
        {
            if (companion == null) return;
            bool zh = companion.chinese;
            if (Event.current.type == EventType.KeyDown && Event.current.keyCode == KeyCode.Escape)
            {
                companion.Stop();
                message = zh ? "已停下" : "Stopped";
                Event.current.Use();
            }
            float width = Mathf.Min(690, Screen.width - 20);
            GUILayout.BeginArea(new Rect(10, 10, width, Mathf.Min(252, Screen.height - 20)), GUI.skin.box);
            GUILayout.BeginHorizontal();
            GUILayout.Label("GAMECUE    /    " + companion.Status);
            if (GUILayout.Button(zh ? "重置" : "Reset")) ResetRoom();
            if (GUILayout.Button(zh ? "EN" : "中文"))
            {
                companion.chinese = !zh;
                companion.Prepare();
            }
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            bool scoped = GUILayout.Toggle(companion.experimental, zh ? "分句判断" : "Scoped phrasing");
            bool wet = GUILayout.Toggle(companion.wetWood, zh ? "柴是湿的" : "Wet wood");
            bool locked = GUILayout.Toggle(companion.redLocked, zh ? "红伞锁住" : "Red locked");
            if (scoped != companion.experimental || wet != companion.wetWood || locked != companion.redLocked)
            {
                companion.experimental = scoped;
                companion.wetWood = wet;
                companion.redLocked = locked;
                companion.Prepare();
            }
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            Preset(zh ? "改口" : "Correct", zh ? "红色，等等，换成蓝的" : "Red, wait, switch to blue");
            Preset(zh ? "离你近" : "Near you", zh ? "给我离你近的那把" : "Bring the one closest to you");
            Preset(zh ? "省力" : "Easiest", zh ? "拿最顺手的那把" : "Easiest to reach");
            Preset(zh ? "炉子" : "Stove", zh ? "生火" : "Light the stove");
            Preset(zh ? "门口" : "Door", zh ? "走到门口" : "Walk to the door");
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            line = GUILayout.TextField(line, 180, GUILayout.ExpandWidth(true));
            if (GUILayout.Button(zh ? "询问" : "Ask")) { message = ""; companion.Submit(line); }
            GUILayout.EndHorizontal();
            var turn = companion.Current;
            GUILayout.Label(turn == null ? message : $"{turn.Route}   {turn.TargetId}   /   {turn.Reason}   {turn.Text}   {turn.ElapsedMs:F2} ms");
            GUILayout.BeginHorizontal();
            bool enabledBefore = GUI.enabled;
            GUI.enabled = enabledBefore && turn != null && turn.CanConfirm;
            if (GUILayout.Button(zh ? "确认" : "Confirm")) Apply(turn);
            GUI.enabled = enabledBefore;
            if (GUILayout.Button(zh ? "停下   Esc" : "Stop   Esc"))
            {
                companion.Stop();
                message = zh ? "已停下" : "Stopped";
            }
            GUILayout.EndHorizontal();
            GUILayout.EndArea();
        }

        void Preset(string label, string text)
        {
            if (!GUILayout.Button(label)) return;
            line = text;
            message = "";
            companion.Prepare();
            companion.Submit(line);
        }
    }
}
