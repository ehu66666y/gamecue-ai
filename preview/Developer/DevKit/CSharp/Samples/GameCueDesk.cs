using System;
using System.IO;
using LSM.GameAI.Cooperation;
using UnityEngine;

namespace GameCueSamples
{
    /// <summary>Attach to one empty GameObject. No scene wiring or input package needed.</summary>
    [DisallowMultipleComponent]
    [AddComponentMenu("GameCue/Stock Desk")]
    public sealed class GameCueDesk : MonoBehaviour
    {
        [Tooltip("Optional. Defaults to Resources/GameCueLab.bytes.")]
        [SerializeField] TextAsset model = null;
        [Tooltip("Set before entering Play mode. Use a font with Chinese glyphs for this option.")]
        [SerializeField] bool chineseUI = false;
        [SerializeField] Font textFont = null;

        readonly LabelDesk desk = new LabelDesk();
        CommandPort port;
        CommandPort.View confirmPress, settlePress;
        string request, heading, body;
        long deadline;
        static long Now => (long)(Time.realtimeSinceStartupAsDouble * 1000);
        string T(string en, string zh) => chineseUI ? zh : en;

        void OnEnable()
        {
            request = T("Label the spool rack.", "给线轴架贴签。");
            var asset = model != null ? model : Resources.Load<TextAsset>("GameCueLab");
            try
            {
                if (asset != null) port = desk.Connect(new SpeechHead(asset.bytes));
            }
            catch (InvalidDataException) { port = null; }
            if (port == null) Show("MODEL", T("Check Resources/GameCueLab.bytes.", "请检查 Resources/GameCueLab.bytes。"));
            else Show(T("READY", "就绪"), T("Preview, then show the rack and preview again.", "先预览，再显示线轴架，重新预览。"));
        }

        void OnDisable()
        {
            port?.Stop();
            port = null;
            confirmPress = settlePress = null;
        }

        void OnApplicationFocus(bool focused) { if (!focused) Interrupt(); }
        void OnApplicationPause(bool paused) { if (paused) Interrupt(); }
        void Update()
        {
            if (port?.Pending == null || Now < deadline) return;
            port.Stop();
            Show(T("EXPIRED", "已过期"), T("Preview again.", "请重新预览。"));
        }

        void Show(string title, string message)
        {
            heading = title;
            body = message;
            confirmPress = settlePress = null;
        }

        void Ask()
        {
            long tick = Now;
            var view = port.Ask(request, tick);
            deadline = tick + LabelDesk.TtlMs;
            if (view.Reason == "too_long")
            {
                Show("TOO LONG", T("Shorten the request. The entire line was rejected.", "请缩短请求。超长输入已整句拒绝。"));
                return;
            }
            switch (view.Route)
            {
                case "preview":
                    Show("PREVIEW", string.Format(T("Label {0}? Confirm to reserve it.", "要给{0}贴签吗？确认后只预留物品。"), Item(view.TargetId)));
                    break;
                case "clarify":
                    Show("CLARIFY", T("Name a visible, available item or show the rack.", "请指明可用的物品，或先显示线轴架。"));
                    break;
                case "cancel":
                    Show("CANCEL", T("Request withdrawn. Nothing pending.", "已取消，没有待处理请求。"));
                    break;
                case "none":
                    Show("NONE", T("Return this line to dialogue.", "交还给对话系统。"));
                    break;
                default:
                    Show(view.Route.ToUpperInvariant(), T("No action available. Preview again.", "没有可执行的动作，请重新预览。"));
                    break;
            }
        }

        void Begin(CommandPort.View view)
        {
            if (view == null || view != port.Pending || port.Running) return;
            if (port.Confirm(view, Now))
                Show("RESERVED", string.Format(T("{0} reserved. Apply once or stop.", "已预留{0}。可以贴签或停止。"), Item(view.TargetId)));
            else Show("BLOCKED", T("No reservation. Check the desk and preview again.", "未能预留，请检查桌面并重新预览。"));
        }

        void Apply(CommandPort.View view)
        {
            if (view == null || view != port.Pending || !port.Running) return;
            if (port.Settle(view, Now))
                Show("VERIFIED", string.Format(T("{0} has a label.", "{0}已贴签。"), Item(view.TargetId)));
            else Show("UNVERIFIED", T("Check the desk. No automatic retry.", "请核对桌面，不会自动重试。"));
        }

        void Stop()
        {
            if (port == null) return;
            port.Stop();
            Show("STOP", T("Stopped directly by the game.", "游戏已直接停止请求。"));
        }

        void Interrupt() { if (port?.Pending != null) Stop(); }

        void Change(Action change)
        {
            port.Stop();
            change();
            Show(T("DESK CHANGED", "桌面已变更"), T("Preview again using the current desk.", "请按当前桌面重新预览。"));
        }

        string Item(string id) => id == "spool" ? T("Spool", "线轴") :
            id == "lantern" ? T("Lantern", "灯笼") : T("Spool rack", "线轴架");

        string Stock(string id)
        {
            string status = id == "rack" && !desk.RackHere ? T("Hidden", "隐藏") :
                desk.Tagged(id) ? T("Tagged", "已贴签") :
                desk.Allowed ? T("Available", "可用") : T("Locked", "锁定");
            return Item(id) + "   /   " + status;
        }

        static readonly Color Paper = new Color32(246, 240, 223, 255);
        static readonly Color Ink = new Color32(24, 61, 56, 255);
        static readonly Color Moss = new Color32(35, 100, 81, 255);
        static readonly Color Brick = new Color32(155, 56, 39, 255);
        static readonly Color Wash = new Color32(225, 231, 215, 255);
        GUIStyle label, button, field;

        void Styles()
        {
            if (label != null) return;
            label = new GUIStyle { font = textFont, alignment = TextAnchor.MiddleLeft };
            label.normal.textColor = Ink;
            button = new GUIStyle(label) { alignment = TextAnchor.MiddleCenter, fontSize = 16 };
            field = new GUIStyle(GUI.skin.textField) { font = textFont, alignment = TextAnchor.MiddleLeft, fontSize = 17 };
            field.padding = new RectOffset(10, 10, 0, 0);
        }

        static void Fill(Rect area, Color color)
        {
            var old = GUI.color;
            GUI.color = color;
            GUI.DrawTexture(area, Texture2D.whiteTexture);
            GUI.color = old;
        }

        void Text(float x, float y, float width, string words, int size = 16)
        {
            label.fontSize = size;
            GUI.Label(new Rect(x, y, width, size + 6), words, label);
        }

        bool Button(Rect area, string words, Color color, bool active = true)
        {
            bool hover = area.Contains(Event.current.mousePosition);
            var bg = hover ? Color.Lerp(color, Paper, GUIUtility.hotControl == 0 ? .12f : .22f) : color;
            Fill(area, active ? bg : Wash);
            button.normal.textColor = button.hover.textColor = button.active.textColor = active ? Paper : Ink;
            bool previous = GUI.enabled;
            GUI.enabled = previous && active;
            bool clicked = GUI.Button(area, words, button);
            GUI.enabled = previous;
            return clicked && active;
        }

        void OnGUI()
        {
            var e = Event.current;
            if (e.type == EventType.KeyDown && e.keyCode == KeyCode.Escape) { Stop(); e.Use(); }
            Styles();
            var old = GUI.matrix;
            try
            {
                float scale = Mathf.Min(Screen.width / 800f, Screen.height / 474f);
                if (scale <= 0) return;
                Fill(new Rect(0, 0, Screen.width, Screen.height), Ink);
                var origin = new Vector3((Screen.width - 800 * scale) / 2, (Screen.height - 474 * scale) / 2);
                GUI.matrix = Matrix4x4.TRS(origin, Quaternion.identity, new Vector3(scale, scale, 1));
                DrawDesk(e);
            }
            finally { GUI.matrix = old; }
        }

        void DrawDesk(Event e)
        {
            bool ready = port != null;
            Fill(new Rect(0, 0, 800, 474), Paper);
            Text(32, 16, 500, T("KITE WORKSHOP    /    01", "纸鸢作坊    /    01"), 14);
            Text(30, 35, 500, T("Stock desk", "物料台"), 27);
            if (Button(new Rect(612, 22, 156, 42), T("Stop   /   Esc", "停止   /   Esc"), Brick)) Stop();
            Fill(new Rect(32, 80, 736, 2), Ink);
            Text(32, 98, 236, Stock("spool"));
            Text(282, 98, 236, Stock("lantern"));
            Text(532, 98, 236, Stock("rack"));
            if (Button(new Rect(32, 132, 236, 42), desk.RackHere ? T("Hide rack", "隐藏线轴架") :
                T("Show rack", "显示线轴架"), Ink, ready)) Change(desk.ToggleRack);
            if (Button(new Rect(282, 132, 236, 42), desk.Allowed ? T("Withdraw access", "撤回权限") :
                T("Restore access", "恢复权限"), Ink, ready)) Change(desk.TogglePermission);
            if (Button(new Rect(532, 132, 236, 42), T("Replace stock", "更换整批物品"), Ink, ready)) Change(desk.ReplaceItems);

            Text(32, 191, 736, T("Request    /    Try “Stop!” or “Do you have to label the spool every time?”",
                "输入请求    /    也可以试试“取消。”或“明天早餐吃啥？”"), 15);
            var edited = GUI.TextField(new Rect(32, 219, 566, 42), request, field);
            if (edited != request) { request = edited; Interrupt(); }
            if (Button(new Rect(612, 219, 156, 42), T("Preview", "预览"), Moss, ready)) Ask();
            Fill(new Rect(32, 279, 736, 79), Wash);
            Fill(new Rect(32, 279, 4, 79), Moss);
            Text(50, 288, 610, heading, 15);
            Text(50, 316, 710, body, 18);

            var first = new Rect(32, 376, 361, 42);
            var second = new Rect(407, 376, 361, 42);
            bool pending = port?.Pending != null;
            if (pending) Text(696, 288, 72, Mathf.CeilToInt(Mathf.Max(0, deadline - Now) / 1000f) + " s", 15);
            // Bind the exact displayed receipt on pointer down, never on release.
            if (e.type == EventType.MouseDown && e.button == 0)
            {
                confirmPress = pending && !port.Running && first.Contains(e.mousePosition) ? port.Pending : null;
                settlePress = pending && port.Running && second.Contains(e.mousePosition) ? port.Pending : null;
            }
            if (Button(first, T("1    Confirm target", "1    确认目标"), Moss, pending && !port.Running)) Begin(confirmPress);
            if (Button(second, T("2    Apply label", "2    贴签"), Moss, pending && port.Running)) Apply(settlePress);
            if (e.rawType == EventType.MouseUp) confirmPress = settlePress = null;
            Text(32, 433, 736, T("30 s per request. Only step 2 labels an item. Editing the request stops it.",
                "每次请求有效期 30 秒。只有第 2 步会贴签。修改输入即可停止。"), 15);
        }
    }
}
