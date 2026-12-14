using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace LSM.GameAI.Unity
{
    /// <summary>Offline Rain Shelter demo. All scene objects are generated under this component.</summary>
    [DisallowMultipleComponent, AddComponentMenu("GameCue AI/Perception Playground")]
    public sealed class GameCuePerceptionPlayground : MonoBehaviour
    {
        public bool chinese;
        [Tooltip("Optional unlit shader for a custom render pipeline. The menu assigns the active pipeline's shader.")]
        public Shader paint;
        public static Shader RecommendedShader() => RainShelterStage.FindPaint();
        public PerceptionFrame View => Showing ? room.View : null;
        public Percept LastSound => Showing ? room.Sound : null;
        public Interaction Current => room?.Current;
        public string Status => room?.Status ?? "inactive";
        public int OpenCount => stage?.OpenCount ?? 0;

        RainShelterStage stage;
        RainShelterSession room;
        GameCuePlayground house;
        bool inHouse, returnToShelter;
        internal bool Showing => room != null && !inHouse;
        bool HasHouse => house != null && house.isActiveAndEnabled && house.companion != null;
        Interaction pressed;
        int confirmControl;
        double fraction;
        string input = "", last = "red";
        Vector2 scroll;
        readonly HashSet<KeyCode> held = new HashSet<KeyCode>();
        const string Field = "RainShelter.Target";

        void OnEnable()
        {
            if (Application.isPlaying) BeginRoom();
        }

        // Also used by the editor smoke test in a temporary scene, without entering Play mode.
        public void BeginRoom()
        {
            if (stage != null || !isActiveAndEnabled) return;
            stage = new RainShelterStage(transform, paint);
            room = new RainShelterSession(stage.Scan, stage.Resolve, stage.Apply);
            room.Chime();
            stage.Ring(room.Sound);
            Layout(out _, out _);
            // Only coordinate the two supplied demo overlays. Leave other scenes,
            // cameras, scripts and input settings alone.
            if (Application.isPlaying)
            {
                house = FindObjectOfType<GameCuePlayground>();
                if (house != null) house.Shelter = this;
            }
        }

        public void EndRoom()
        {
            if (house != null && house.Shelter == this) house.Shelter = null;
            house = null;
            inHouse = returnToShelter = false;
            pressed = null;
            confirmControl = 0;
            held.Clear();
            room?.Cancel();
            room = null;
            stage?.Dispose();
            stage = null;
            DropPaint();
            input = "";
            last = "red";
            fraction = 0;
        }

        void OnDisable() => EndRoom();
        void OnDestroy() => EndRoom();

        internal void ReturnFromHouse() => returnToShelter = true;

        void VisitHouse()
        {
            GUI.FocusControl(null);
            pressed = null;
            held.Clear();
            room.Cancel("idle");
            stage.SetVisible(false);
            inHouse = true;
        }

        void OnApplicationFocus(bool focused)
        {
            if (focused) return;
            held.Clear();
            pressed = null;
            if (Current != null) room.Cancel();
        }

        void Update()
        {
            if (stage == null) return;
            if (inHouse)
            {
                if (HasHouse && !returnToShelter) return;
                inHouse = returnToShelter = false;
                stage.SetVisible(true);
                room.Changed(true);
            }
            Layout(out _, out _);
            fraction += Time.deltaTime * RainShelterSession.Rate;
            int ticks = (int)fraction;
            fraction -= ticks;
            // While a receipt is live, also check for external visibility changes between ticks.
            stage.Animate(Time.deltaTime);
            // IMGUI receives Esc, edits and button releases after Update. Give it the
            // frame that reaches the due tick before the final independent scan.
            if (ticks != 0 || Current != null)
                SampleAfter(ticks, Current?.State == "running" && room.Remaining == 0);
        }

        public void AdvanceTicks(int ticks)
        {
            if (ticks < 0) throw new ArgumentOutOfRangeException(nameof(ticks));
            if (!Showing) return;
            stage.Animate(ticks / (float)RainShelterSession.Rate);
            SampleAfter(ticks);
        }

        void SampleAfter(int ticks, bool allowEffect = true)
        {
            room.Advance(checked(room.Tick + ticks), allowEffect);
            if (pressed != Current) pressed = null;
        }

        public void Edit(string text)
        {
            input = text ?? "";
            pressed = null;
            room?.Cancel("edited");
        }

        public bool Preview(string text)
        {
            if (!Showing) return false;
            input = text ?? "";
            pressed = null;
            if (!room.Preview(input)) return false;
            last = Current.Target.Id;
            return true;
        }

        public bool Confirm(Interaction displayed)
        {
            pressed = null;
            return Showing && room.Confirm(displayed);
        }

        public bool Command(KeyCode key)
        {
            if (!Showing) return false;
            switch (key)
            {
                case KeyCode.W: stage.Pose(!stage.Closed, stage.Turned, stage.Far); room.Changed(false); break;
                case KeyCode.F: stage.Pose(stage.Closed, !stage.Turned, stage.Far); room.Changed(false); break;
                case KeyCode.A: case KeyCode.D:
                    stage.Pose(stage.Closed, stage.Turned, key == KeyCode.A);
                    room.Changed(false);
                    break;
                case KeyCode.L: room.Chime(); stage.Ring(room.Sound); break;
                case KeyCode.X: stage.Replace(last); room.Changed(true); break;
                case KeyCode.H: stage.Permitted = !stage.Permitted; room.Changed(true); break;
                case KeyCode.Alpha1: case KeyCode.Alpha2:
                    // A hidden button must not reveal an item's name through its shortcut.
                    string id = key == KeyCode.Alpha1 ? "red" : "blue";
                    if (View == null || !View.Items.Any(i => i.Id == id)) room.Cancel("unseen");
                    else Preview(NameOf(id));
                    break;
                case KeyCode.P: case KeyCode.Return: case KeyCode.KeypadEnter: Preview(input); break;
                case KeyCode.C: Confirm(Current); break;
                case KeyCode.Escape: room.Cancel(); input = ""; break;
                case KeyCode.T: AdvanceTicks(10 * RainShelterSession.Rate); break;
                case KeyCode.R:
                    stage.Reset();
                    room.Reset();
                    stage.Ring(room.Sound);
                    fraction = 0;
                    input = "";
                    last = "red";
                    break;
                default: return false;
            }
            pressed = null;
            return true;
        }

        void Keyboard()
        {
            var e = Event.current;
            if (e.rawType == EventType.KeyUp) held.Remove(e.keyCode);
            if (e.type != EventType.KeyDown || e.alt || e.control || e.command || e.keyCode == KeyCode.None) return;
            if (GUI.GetNameOfFocusedControl() == Field &&
                e.keyCode != KeyCode.Escape && e.keyCode != KeyCode.Return && e.keyCode != KeyCode.KeypadEnter) return;
            if (!held.Add(e.keyCode)) { e.Use(); return; }
            if (!Command(e.keyCode)) { held.Remove(e.keyCode); return; }
            GUI.FocusControl(null);
            e.Use();
        }

        string T(string en, string zh) => chinese ? zh : en;
        string NameOf(string id) => id == "red" ? T("Red umbrella", "红伞") : T("Blue umbrella", "蓝伞");
        string Sector(string value)
        {
            switch (value)
            {
                case "left": return T("left", "左侧");
                case "right": return T("right", "右侧");
                case "front": return T("ahead", "前方");
                default: return T("direction unknown", "方向不明");
            }
        }

        string Sight(ObservedItem[] visible)
        {
            if (View == null) return T("Observation unavailable", "本次观察无效");
            if (!stage.Permitted) return T("Permission withdrawn", "使用许可已收回");
            if (visible.Length > 0) return string.Join("   /   ", visible.Select(i => NameOf(i.Id)));
            if (View.Reason == "glimpse") return T("Only a silhouette", "只能看见轮廓");
            if (View.Reason == "last_seen") return T("Last seen", "先前看见") + "  ·  " + Sector(View.Direction) +
                "  ·  " + (View.Age / 10f).ToString("0.0") + T("s ago", " 秒前");
            return T("No clear target", "未看清目标");
        }

        string Message()
        {
            switch (Status)
            {
                case "preview": return T("Open this one?  ", "要打开这把伞吗？  ") + NameOf(Current.Target.Id);
                case "running": return T("Getting ready. Cancel to stop.", "准备开伞。现在仍可取消。");
                case "opened": return T("Umbrella opened. Swap to try again.", "伞已打开。换一把可以再试。");
                case "choose": return T("I can see two. Which one?", "我看清了两把伞。你想开哪把？");
                case "cancelled": return T("Stopped. Choose again to continue.", "已停下。请重新选择。");
                case "edited": return T("Use a color, or leave blank for any umbrella.", "输入颜色，或留空让我找伞。");
                case "unknown": return T("Try red, blue or a blank field.", "请用红、蓝，或留空。");
                case "expired": return T("That preview expired. Request a new one.", "预览已过期，请重新选择。");
                case "invalid": case "lost": return T("Conditions changed. Choose again.", "情况有变，旧确认已失效。");
                case "unseen": return T("I need a clear view and permission first.", "要先看清目标，并得到使用许可。");
            }
            if (!stage.Permitted) return T("Restore permission with H.", "按 H 恢复使用许可。");
            if (stage.Closed) return T("Raise the screen with W and look again.", "按 W 升起竹帘，再看一眼。");
            if (stage.Turned) return T("Turn back with F.", "按 F 转回身。");
            if (stage.Far) return T("Step closer with D.", "按 D 靠近一步。");
            return T("Choose a visible umbrella to preview.", "选择一把看清的伞，先预览再确认。");
        }

        // The camera and the field notes share the screen without covering the scene.
        void Layout(out Rect panel, out float scale)
        {
            bool landscape = Screen.width > Screen.height;
            scale = Mathf.Clamp(landscape ? Mathf.Min(Screen.width / 1180f, Screen.height / 720f) :
                Mathf.Min(Screen.width / 480f, Screen.height / 1240f), .8f, 2.5f);
            float w = Mathf.Max(1, Screen.width) / scale, h = Mathf.Max(1, Screen.height) / scale;
            bool side = w >= 768 && landscape;
            float width = side ? Mathf.Clamp(w * .35f, 396, 466) : w;
            float height = side ? h : h * .55f;
            panel = new Rect(w - width, h - height, width, height);
            stage.FrameCamera(side ? new Rect(0, 0, 1 - width / w, 1) : new Rect(0, .55f, 1, .45f));
        }

        readonly List<Texture2D> textures = new List<Texture2D>();
        Texture2D paper, wash, ink, brass;
        Font font;
        GUIStyle title, text, small, section, button, action, field;

        Texture2D Swatch(byte r, byte g, byte b)
        {
            var surface = new Texture2D(1, 1) { hideFlags = HideFlags.DontSave };
            textures.Add(surface);
            surface.SetPixel(0, 0, new Color32(r, g, b, 255));
            surface.Apply(false, true);
            return surface;
        }

        void PreparePaint()
        {
            if (paper != null) return;
            paper = Swatch(246, 240, 219);
            wash = Swatch(223, 226, 204);
            ink = Swatch(22, 73, 65);
            brass = Swatch(233, 184, 99);
            font = Font.CreateDynamicFontFromOSFont(new[] { "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "Arial" }, 18);
            Color dark = new Color32(25, 58, 53, 255);
            GUIStyle Label(int size, bool bold = false) => new GUIStyle(GUI.skin.label) {
                font = font, fontSize = size, fontStyle = bold ? FontStyle.Bold : FontStyle.Normal,
                normal = { textColor = dark }, alignment = TextAnchor.MiddleLeft, wordWrap = true,
                padding = new RectOffset(0, 0, 0, 0), richText = false
            };
            title = Label(27, true);
            text = Label(16);
            small = Label(14);
            section = Label(14, true);
            button = new GUIStyle(Label(15, true)) {
                alignment = TextAnchor.MiddleCenter, normal = { background = wash },
                hover = { background = brass, textColor = dark }, active = { background = ink, textColor = Color.white }
            };
            action = new GUIStyle(button) { normal = { background = ink, textColor = Color.white } };
            field = new GUIStyle(GUI.skin.textField) { font = font, fontSize = 16, alignment = TextAnchor.MiddleLeft,
                padding = new RectOffset(10, 6, 0, 0), normal = { background = Texture2D.whiteTexture, textColor = dark },
                focused = { background = Texture2D.whiteTexture, textColor = dark } };
        }

        void DropPaint()
        {
            foreach (var texture in textures) Destroy(texture);
            textures.Clear();
            if (font != null) Destroy(font);
            font = null;
            paper = null;
        }

        void KeyButton(Rect bounds, string caption, KeyCode key, bool enabledHere = true)
        {
            bool prior = GUI.enabled;
            GUI.enabled = prior && enabledHere;
            bool hit = GUI.Button(bounds, caption, button);
            GUI.enabled = prior;
            if (hit) { GUI.FocusControl(null); Command(key); }
        }

        void ConfirmButton(Rect bounds)
        {
            var shown = Current;
            var e = Event.current;
            bool down = e.type == EventType.MouseDown && e.button == 0 && bounds.Contains(e.mousePosition);
            bool up = e.rawType == EventType.MouseUp && e.button == 0;
            bool lost = e.rawType == EventType.Ignore;
            bool prior = GUI.enabled;
            GUI.enabled = prior && shown?.State == "preview";
            bool hit = GUI.Button(bounds, T("C    Confirm opening", "C    确认开伞"), action);
            if (down && GUI.enabled && e.type == EventType.Used && GUIUtility.hotControl != 0)
            {
                pressed = shown;
                confirmControl = GUIUtility.hotControl;
            }
            GUI.enabled = prior;
            if (!up && !lost) return;
            if (confirmControl != 0 && GUIUtility.hotControl == confirmControl) GUIUtility.hotControl = 0;
            confirmControl = 0;
            var original = pressed;
            pressed = null;
            if (up && hit && original != null && original == shown) Confirm(original);
        }

        void OnGUI()
        {
            if (!Showing || !Application.isPlaying) return;
            Layout(out var panel, out float scale);
            PreparePaint();
            var saved = GUI.matrix;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1));
            try
            {
                Keyboard();
                GUI.DrawTexture(panel, paper);
                panel.yMin += Mathf.Max(0, (panel.height - 647) * .4f);
                float width = panel.width - (panel.height < 647 ? 19 : 0);
                scroll = GUI.BeginScrollView(panel, scroll, new Rect(0, 0, width, 647));
                try { Notes(width); }
                finally { GUI.EndScrollView(); }
            }
            finally { GUI.matrix = saved; }
        }

        void Notes(float width)
        {
            float w = width - 40, half = (w - 8) / 2, third = (w - 16) / 3;
            Rect Row(float y, float h = 36) => new Rect(20, y, w, h);
            Rect Pair(int i, float y) => new Rect(20 + i * (half + 8), y, half, 36);
            Rect Cell(int i, float y) => new Rect(20 + i * (third + 8), y, third, 36);
            GUI.Label(new Rect(20, 12, w - 145, 44), T("Rain Shelter", "雨亭"), title);
            if (GUI.Button(new Rect(width - 164, 17, 58, 32), T("中文", "EN"), button))
            {
                chinese = !chinese;
                GUI.FocusControl(null);
                pressed = null;
            }
            KeyButton(new Rect(width - 100, 17, 80, 32), T("R  Reset", "R  复位"), KeyCode.R);
            GUI.Label(Row(59, 24), T("MEI   /   ELIGIBLE TARGETS", "小梅   /   可操作的目标"), section);
            var visible = View?.Items ?? Array.Empty<ObservedItem>();
            GUI.Label(Row(85, 30), Sight(visible), text);
            var sound = LastSound;
            string hearing = sound == null ? T("Quiet", "安静") :
                (sound.Strength < Percept.Localized ? T("Faint sound", "微弱声响") : T("Sound", "声响")) +
                "   ·   " + Sector(sound.Direction) + "   ·   " + sound.Strength + "/100";
            GUI.Label(Row(117, 24), hearing, small);
            GUI.DrawTexture(Row(149, 2), wash);
            if (View?.Reason == "last_seen")
                GUI.DrawTexture(new Rect(20, 149, w * View.Confidence / 100, 2), brass);
            KeyButton(Pair(0, 169), stage.Closed ? T("W  Raise screen", "W  升起竹帘") : T("W  Lower screen", "W  放下竹帘"), KeyCode.W);
            KeyButton(Pair(1, 169), stage.Turned ? T("F  Face stands", "F  转回身") : T("F  Turn away", "F  转身"), KeyCode.F);
            KeyButton(Cell(0, 213), T("A  Back", "A  退远"), KeyCode.A, !stage.Far);
            KeyButton(Cell(1, 213), T("D  Near", "D  靠近"), KeyCode.D, stage.Far);
            KeyButton(Cell(2, 213), T("L  Chime", "L  响铃"), KeyCode.L);
            KeyButton(Cell(0, 257), T("X  Swap", "X  换伞"), KeyCode.X);
            KeyButton(Cell(1, 257), stage.Permitted ? T("H  Revoke", "H  收回许可") : T("H  Allow", "H  恢复许可"), KeyCode.H);
            KeyButton(Cell(2, 257), T("T  +10 s", "T  +10 秒"), KeyCode.T);
            GUI.Label(Row(310, 29), T("REQUEST   /   Pick one or type a color", "请求   /   选择目标，或输入颜色"), section);
            bool red = visible.Any(i => i.Id == "red"), blue = visible.Any(i => i.Id == "blue");
            KeyButton(Pair(0, 345), red ? "1   " + NameOf("red") : "1    —", KeyCode.Alpha1, red);
            KeyButton(Pair(1, 345), blue ? "2   " + NameOf("blue") : "2    —", KeyCode.Alpha2, blue);
            GUI.SetNextControlName(Field);
            var edited = GUI.TextField(new Rect(20, 389, w - third - 8, 36), input, 32, field);
            if (edited != input) Edit(edited);
            KeyButton(Cell(2, 389), T("P  Preview", "P  预览"), KeyCode.P);
            GUI.DrawTexture(Row(441, 89), wash);
            GUI.Label(new Rect(34, 445, w - 28, 47), Message(), text);
            bool running = Current?.State == "running";
            if (Current != null)
            {
                float remaining = room.Remaining / (float)RainShelterSession.Rate;
                string label = room.TooLate ? T("Too late. Expires in ", "来不及复核，剩余  ") :
                    running ? T("Final check in ", "开伞复核倒计时  ") : T("Preview expires in ", "预览有效期  ");
                GUI.Label(new Rect(34, 492, w - 28, 27), label + remaining.ToString("0.0") + " s", small);
                float progress = room.Remaining / (float)(running ? RainShelterSession.ActionTicks : RainShelterSession.PreviewTicks);
                GUI.DrawTexture(new Rect(20, 526, w * (running ? 1 - progress : progress), 4), running ? brass : ink);
            }
            ConfirmButton(new Rect(20, 544, w - third - 8, 41));
            KeyButton(new Rect(width - 20 - third, 544, third, 41), T("Esc  Stop", "Esc  取消"), KeyCode.Escape);
            if (HasHouse)
            {
                GUI.Label(new Rect(20, 597, w - third - 8, 38),
                    T("Edits and swaps cancel. Confirm again.", "改口或换伞后，要重新确认。"), small);
                if (GUI.Button(Cell(2, 598), T("Rain House", "回小屋"), button)) VisitHouse();
            }
            else GUI.Label(Row(597, 38), T("Editing stops the request. A new umbrella needs a new confirmation.",
                "改口会停下当前动作。换成同色的新伞也要重新确认。"), small);
        }
    }
}
