using System;
using System.IO;
using LSM.GameAI.Cooperation;
using UnityEngine;

namespace GameCueSamples
{
    /// <summary>Attach to an empty GameObject. No Canvas or input package required.</summary>
    [DisallowMultipleComponent]
    [AddComponentMenu("GameCue/Umbrella Counter")]
    public sealed class GameCueUmbrellas : MonoBehaviour
    {
        [SerializeField] bool chineseUI = false;
        [Tooltip("Optional. Choose a font with Chinese glyphs if the platform lacks a fallback.")]
        [SerializeField] Font textFont = null;
        static readonly Color Paper = new Color32(246, 238, 220, 255);
        static readonly Color Ink = new Color32(20, 47, 57, 255);
        static readonly Color Teal = new Color32(23, 98, 91, 255);
        static readonly Color Red = new Color32(166, 52, 50, 255);
        static readonly Color Gold = new Color32(255, 206, 112, 255);
        static readonly Color Faded = new Color32(220, 217, 204, 255);
        static readonly string[] Tools = { "language", "reset", "stop", "a", "b", "swap", "tie", "replay", "ask", "first", "second" };
        static long Now => (long)(Time.realtimeSinceStartupAsDouble * 1000);
        UmbrellaCounter world;
        Texture2D artwork;
        GUIStyle text, button, input;
        ReferencePort.View held;
        string stage, control, line;

        string Word(string key, string insert = "")
        {
            if (!UmbrellaLayout.Words.TryGetValue(key, out var words)) words = UmbrellaLayout.Words["clarify"];
            return words[chineseUI ? 1 : 0].Replace("@", insert);
        }

        void OnEnable()
        {
            line = chineseUI ? UmbrellaCounter.Chinese : UmbrellaCounter.English;
            artwork = Resources.Load<Texture2D>("GameCueRainLane");
            var asset = Resources.Load<TextAsset>("GameCueLab");
            try
            {
                if (asset != null && artwork != null) world = new UmbrellaCounter(new SpeechHead(asset.bytes));
            }
            catch (InvalidDataException) { world = null; }
        }

        void OnDisable()
        {
            world?.Stop();
            world = null;
            held = null;
        }

        void OnApplicationFocus(bool focus) { if (!focus) Stop(); }
        void OnApplicationPause(bool paused) { if (paused) Stop(); }
        void Update() { world?.Expire(Now); }

        void Stop(string reason = "cancel")
        {
            held = null;
            world?.Stop(reason);
        }

        static Rect Box(string key)
        {
            var b = UmbrellaLayout.Boxes[key];
            return new Rect(b[0], b[1], b[2], b[3]);
        }

        static void Fill(Rect rect, Color color)
        {
            Color old = GUI.color;
            GUI.color = color;
            GUI.DrawTexture(rect, Texture2D.whiteTexture);
            GUI.color = old;
        }

        void Print(Rect rect, string value, int size, Color color, TextAnchor align = TextAnchor.MiddleLeft)
        {
            text.fontSize = size;
            text.alignment = align;
            text.normal.textColor = color;
            GUI.Label(rect, value, text);
        }

        void Art(Rect dest, int x, int y, int w, int h)
        {
            if (artwork == null) return;
            GUI.DrawTextureWithTexCoords(dest, artwork,
                new Rect(x / 904f, 1 - (y + h) / 360f, w / 904f, h / 360f));
        }

        void Item(string id, int x, int offset, int width, string selected)
        {
            bool taken = world.Hand == id;
            if (!taken) Art(new Rect(x - width / 2, 82, width, 150), offset, 210, width, 150);
            else Art(new Rect(831, 432, 82, 64), offset, 210, width, 150);
            Print(new Rect(x - 78, 243, 156, 30), Word(taken ? "taken" : id), 16,
                id == selected ? Gold : Paper, TextAnchor.MiddleCenter);
            if (id == selected) Fill(new Rect(x - 64, 276, 128, 3), Gold);
        }

        void DrawBoard(string target)
        {
            Art(Box("street"), 0, 0, 904, 208);
            if (world == null) return;
            Item("red", UmbrellaCounter.RedX, 0, 192, target);
            Item("blue", UmbrellaCounter.BlueX, 192, 192, target);
            if (world.A) Item("a", world.AX, 384, 136, target);
            if (world.B) Item("b", world.BX, 520, 136, target);
        }

        bool DrawButton(string key, string state, ReferencePort.View view)
        {
            Rect area = Box(key);
            bool active = world != null && world.Hand == "";
            string label = key;
            bool decision = key == "first" || key == "second";
            switch (key)
            {
                case "language": active = true; break;
                case "reset": active = world != null; break;
                case "a": label = world?.A == true ? "hide_a" : "show_a"; break;
                case "b": label = world?.B == true ? "hide_b" : "show_b"; break;
                case "swap": active = active && (world.A || world.B); break;
                case "replay": active = world?.CanReplay == true; break;
                case "first":
                case "second":
                    int index = key == "first" ? 0 : 1;
                    if (view?.Options.Count == 2)
                        label = view.Options[world.ChoiceIndex(index)];
                    else
                    {
                        label = index == 0 ? "confirm" : "deliver";
                        active = state == (index == 0 ? "preview" : "reserved");
                    }
                    break;
            }
            var e = Event.current;
            bool over = area.Contains(e.mousePosition);
            if (active && decision && over && e.type == EventType.MouseDown && e.button == 0)
            {
                held = view;
                stage = state;
                control = key;
            }
            Color color = decision || key == "ask" ? Teal : key == "stop" ? Red : Ink;
            Fill(area, !active ? Faded : over ? Color.Lerp(color, Paper, GUIUtility.hotControl == 0 ? .13f : .23f) : color);
            button.normal.textColor = button.hover.textColor = button.active.textColor = active ? Paper : Ink;
            button.fontSize = decision || key == "ask" ? 18 : 16;
            bool enabled = GUI.enabled;
            GUI.enabled = enabled && active;
            bool clicked = GUI.Button(area, Word(label), button);
            GUI.enabled = enabled;
            return clicked && active;
        }

        void Act(string key)
        {
            long tick = Now;
            string original = chineseUI ? UmbrellaCounter.Chinese : UmbrellaCounter.English;
            var captured = held;
            held = null;
            switch (key)
            {
                case "language":
                    chineseUI = !chineseUI;
                    if (line == UmbrellaCounter.Chinese || line == UmbrellaCounter.English)
                        line = chineseUI ? UmbrellaCounter.Chinese : UmbrellaCounter.English;
                    Stop("ready");
                    break;
                case "reset": world.Change(key); line = original; break;
                case "stop": Stop(); break;
                case "ask": world.Ask(line, tick); break;
                case "replay": world.Replay(tick); break;
                case "first":
                case "second":
                    if (captured == null || captured != world.Pending || control != key || stage != world.State) return;
                    if (captured.Options.Count != 0)
                        world.Choose(captured, world.ChoiceIndex(key == "first" ? 0 : 1), tick);
                    else if (key == "first") world.Reserve(captured, tick);
                    else world.HandOver(captured, tick);
                    break;
                default: world.Change(key); break;
            }
        }

        void Draw()
        {
            if (text == null)
            {
                text = new GUIStyle { font = textFont, richText = false };
                button = new GUIStyle(text) { alignment = TextAnchor.MiddleCenter };
                input = new GUIStyle(GUI.skin.textField) { font = textFont, alignment = TextAnchor.MiddleLeft,
                    fontSize = 19, richText = false, padding = new RectOffset(10, 10, 0, 0) };
                foreach (var s in new[] { input.normal, input.focused, input.hover, input.active })
                {
                    s.background = null;
                    s.textColor = Ink;
                }
            }
            var view = world?.Pending;
            string state = world?.State ?? "error";
            string target = view?.TargetId ?? world?.Hand ?? "";
            string hint = state + "_hint";
            if (!UmbrellaLayout.Words.ContainsKey(hint) || state == "changed" && !world.CanReplay) hint = "retry";
            Fill(new Rect(0, 0, 960, 620), Paper);
            Fill(new Rect(28, 435, 4, 57), Teal);
            Fill(new Rect(28, 569, 904, 1), Faded);
            Print(Box("title"), Word("title"), 30, Ink);
            Print(Box("request"), Word("request"), 16, Ink);
            Print(Box("response"), Word(state, target == "" ? "" : Word(target)), 23, Ink);
            Print(Box("detail"), Word(hint), 16, Ink);
            Print(Box("footer"), Word("footer"), 15, Ink);
            DrawBoard(target);
            if (view != null)
                Print(Box("timer"), Word("timer", Math.Max(0, (world.Deadline - Now + 999) / 1000).ToString()),
                    16, Ink, TextAnchor.MiddleRight);
            bool enabled = GUI.enabled;
            GUI.enabled = enabled && world != null && world.Hand == "";
            Fill(Box("input"), new Color32(255, 252, 244, 255));
            GUI.SetNextControlName("rain_line");
            string edit = GUI.TextField(Box("input"), line, input);
            if (line != edit) { line = edit; Stop("edited"); }
            GUI.enabled = enabled;
            foreach (string key in Tools)
                if (DrawButton(key, state, view)) Act(key);
        }

        void OnGUI()
        {
            var e = Event.current;
            if (e.type == EventType.KeyDown && e.keyCode == KeyCode.Escape) { Stop(); e.Use(); }
            if (e.type == EventType.KeyDown && e.keyCode == KeyCode.Return && world != null &&
                GUI.GetNameOfFocusedControl() == "rain_line") { Act("ask"); e.Use(); }
            var old = GUI.matrix;
            try
            {
                float scale = Mathf.Min(Screen.width / 960f, Screen.height / 620f);
                if (scale <= 0) return;
                Fill(new Rect(0, 0, Screen.width, Screen.height), Ink);
                var origin = new Vector3((Screen.width - 960 * scale) / 2, (Screen.height - 620 * scale) / 2);
                GUI.matrix = Matrix4x4.TRS(origin, Quaternion.identity, new Vector3(scale, scale, 1));
                Draw();
            }
            finally { GUI.matrix = old; }
        }
    }
}
