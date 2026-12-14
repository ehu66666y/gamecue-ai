using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using LSM.GameAI.Unity;
using UnityEditor;
using UnityEngine;

namespace LSM.GameAI.Editor
{
    public sealed class GameCueStudio : EditorWindow
    {
        [Serializable] sealed class Snapshot
        {
            public int version = 1;
            public string input;
            public string actor;
            public string[] ids;
            public float[] distances, player, horizontal;
            public bool hasPlayer, hasHorizontal, effortBlocked;
            public string standard, scoped, grounded, scene;

            public static Snapshot From(GameCueCompanion c, string text)
            {
                var view = c.CaptureContext();
                return new Snapshot {
                    actor = view.Actor, input = text, ids = view.Items.Select(x => x.Id).ToArray(),
                    distances = view.Items.Select(x => x.Distance).ToArray(),
                    hasHorizontal = view.Horizontal.Count == view.Items.Count,
                    effortBlocked = !view.EffortByDistance,
                    horizontal = view.Items.Select(x => view.Horizontal.TryGetValue(x.Id, out float p) ? p : 0).ToArray(),
                    hasPlayer = view.PlayerDistances.Count > 0,
                    player = view.Items.Select(x => view.PlayerDistances.TryGetValue(x.Id, out float d) ? d : 0).ToArray()
                };
            }

            public void Compare()
            {
                if (version != 1 || string.IsNullOrWhiteSpace(input) || input.Length > 256 ||
                    ids == null || ids.Length > 4 || distances?.Length != ids.Length || player?.Length != ids.Length ||
                    hasHorizontal && horizontal?.Length != ids.Length)
                    throw new InvalidDataException("Invalid snapshot.");
                var items = new List<ObservedItem>();
                var origin = new Dictionary<string, float>();
                var axis = new Dictionary<string, float>();
                for (int i = 0; i < ids.Length; i++)
                {
                    items.Add(GameCueCompanion.Describe(ids[i], 1, distances[i]));
                    if (hasPlayer) origin.Add(ids[i], player[i]);
                    if (hasHorizontal) axis.Add(ids[i], horizontal[i]);
                }
                var ctx = new TurnContext(actor, 1, items.ToArray(), origin, axis, !effortBlocked);
                string[] candidates = items.Where(x => x.Verbs.Contains("bring")).Select(x => x.Id).ToArray();
                string Test(TurnPolicy policy)
                {
                    var turns = new ScopedTurns(new InteractionSession(1), policy);
                    if (candidates.Length != 0) turns.Begin(ctx, 0, "bring", candidates);
                    var t = turns.Ask(input, ctx, 1);
                    return $"{t.Route}   {t.TargetId}    /    {t.Reason}    ·    {t.ReturnMs:F3} ms";
                }
                standard = Test(TurnPolicy.Standard);
                scoped = Test(TurnPolicy.Scoped);
                grounded = Test(TurnPolicy.Grounded);
                scene = Test(TurnPolicy.Scene);
            }
        }

        GameCueCompanion actor;
        string line = "Red, wait, switch to blue", warning;
        bool zh;
        Vector2 scroll;
        Snapshot trace;
        CancellationTokenSource verifying;
        string bundleReport;
        bool bundleError;
        string T(string en, string cn) => zh ? cn : en;

        [MenuItem("Tools/GameCue AI/Studio")]
        public static void Open() => GetWindow<GameCueStudio>("GameCue Studio").Show();

        [MenuItem("Tools/GameCue AI/Create demo room")]
        static void AddRoom() => CreateDemo();

        public static GameCueCompanion CreateDemo()
        {
            var root = new GameObject("GameCue · Rain House");
            Undo.RegisterCreatedObjectUndo(root, "Create GameCue room");
            var surfaces = new List<Renderer>();
            var colors = new List<Color>();
            Transform Make(string name, PrimitiveType type, Vector3 p, Vector3 size, Color color)
            {
                var go = GameObject.CreatePrimitive(type);
                go.name = name;
                go.transform.SetParent(root.transform, false);
                go.transform.localPosition = p;
                go.transform.localScale = size;
                var property = new MaterialPropertyBlock();
                property.SetColor("_Color", color);
                property.SetColor("_BaseColor", color);
                var surface = go.GetComponent<Renderer>();
                surface.SetPropertyBlock(property);
                surfaces.Add(surface);
                colors.Add(color);
                return go.transform;
            }
            Make("Floor", PrimitiveType.Cube, new Vector3(0, -.21f, 0), new Vector3(14, .4f, 3), new Color(.36f,.28f,.2f));
            var mei = Make("Mei", PrimitiveType.Capsule, new Vector3(1,1,0), Vector3.one, new Color(.11f,.55f,.48f));
            var c = mei.gameObject.AddComponent<GameCueCompanion>();
            c.player = Make("Player", PrimitiveType.Capsule, new Vector3(-4,1,0), Vector3.one, new Color(.91f,.64f,.26f));
            c.red = Make("Red", PrimitiveType.Sphere, new Vector3(-2.45f,.6f,0), Vector3.one, Color.red);
            c.blue = Make("Blue", PrimitiveType.Sphere, new Vector3(2.45f,.6f,0), Vector3.one, new Color(.1f,.4f,.9f));
            c.door = Make("Door", PrimitiveType.Cube, new Vector3(5,1.5f,0), new Vector3(1.2f,3,.3f), new Color(.37f,.21f,.12f));
            c.stove = Make("Stove", PrimitiveType.Cylinder, new Vector3(-5.65f,.5f,0), new Vector3(1,.5f,1), Color.gray);
            c.dialogue = AssetDatabase.LoadAssetAtPath<TextAsset>("Packages/com.lsm.gameai/Components/Dialogue.json");
            c.chinese = Application.systemLanguage == SystemLanguage.ChineseSimplified || Application.systemLanguage == SystemLanguage.ChineseTraditional;
            c.experimental = true;
            var demo = mei.gameObject.AddComponent<GameCuePlayground>();
            demo.companion = c;
            demo.warmth = Make("Stove glow", PrimitiveType.Sphere, new Vector3(-5.65f,1.12f,0),
                new Vector3(.62f,.55f,.62f), new Color(1,.39f,.12f)).gameObject;
            demo.warmth.SetActive(false);
            demo.surfaces = surfaces.ToArray();
            demo.colors = colors.ToArray();
            if (Camera.main == null)
            {
                var cam = new GameObject("GameCue camera", typeof(Camera)).GetComponent<Camera>();
                cam.transform.SetParent(root.transform, false);
                cam.transform.localPosition = new Vector3(0,2.8f,-12);
                cam.orthographic = true;
                cam.orthographicSize = 5.4f;
                cam.tag = "MainCamera";
            }
            if (UnityEngine.Object.FindObjectOfType<Light>() == null)
            {
                var light = new GameObject("GameCue sun", typeof(Light)).GetComponent<Light>();
                light.transform.SetParent(root.transform, false);
                light.type = LightType.Directional;
                light.transform.rotation = Quaternion.Euler(42,-30,0);
            }
            Selection.activeGameObject = mei.gameObject;
            return c;
        }

        void OnSelectionChange()
        {
            var go = Selection.activeGameObject;
            if (go != null && go.TryGetComponent<GameCueCompanion>(out var current)) actor = current;
            Repaint();
        }

        void OnGUI()
        {
            scroll = EditorGUILayout.BeginScrollView(scroll);
            EditorGUILayout.BeginHorizontal();
            GUILayout.Label("GAMECUE   /   STUDIO", EditorStyles.boldLabel);
            if (GUILayout.Button(zh ? "EN" : "中文", GUILayout.Width(58))) zh = !zh;
            EditorGUILayout.EndHorizontal();
            using (new EditorGUI.DisabledScope(!GameCuePerceptionMenu.Available()))
                if (GUILayout.Button(T("Open Rain Shelter  ·  Limited perception", "打开雨亭  ·  有限感知")))
                    Try(() => GameCuePerceptionMenu.OpenShelter(zh));
            var selected = Selection.activeGameObject;
            if (selected != null && selected.TryGetComponent<GameCuePerceptionPlayground>(out _))
            {
                EditorGUILayout.HelpBox(T("Play and focus the Game view. W raises the screen. Choose 1 or 2, " +
                    "confirm with C and press Esc to stop. No model needed.",
                    "按 Play，点一下 Game 视图。W 升帘，1 或 2 选伞，C 确认，Esc 中止。无需模型。"), MessageType.Info);
                if (actor != null && GUILayout.Button(T("Select previous companion", "选回之前的同伴")))
                    Selection.activeGameObject = actor.gameObject;
            }
            else if (!Application.isPlaying)
                GUILayout.Label(T("Opens a separate unsaved scene. All loaded scenes run together in Play mode.",
                    "雨亭会另开一个未保存的场景。按 Play 时，所有已加载的场景会一起运行。"), EditorStyles.wordWrappedLabel);
            EditorGUILayout.Space();
            using (new EditorGUI.DisabledScope(Application.isPlaying || verifying != null))
                if (GUILayout.Button(T("Verify local model files", "校验本地模型文件"))) VerifyBundle();
            if (verifying != null)
            {
                if (GUILayout.Button(T("Cancel check", "取消校验"))) verifying.Cancel();
            }
            else if (!string.IsNullOrEmpty(bundleReport))
                EditorGUILayout.HelpBox(bundleReport, bundleError ? MessageType.Warning : MessageType.Info);
            actor = (GameCueCompanion)EditorGUILayout.ObjectField(T("Companion", "同伴"), actor, typeof(GameCueCompanion), true);
            using (new EditorGUI.DisabledScope(Application.isPlaying))
                if (GUILayout.Button(T("Create demo room in this scene", "在当前场景创建示例房间"))) actor = CreateDemo();
            EditorGUILayout.Space();
            line = EditorGUILayout.TextField(T("Player input", "玩家输入"), line);
            EditorGUILayout.HelpBox(T("Offline comparison uses visible objects, distances and room X coordinates. No votes or game effects are replayed. " +
                "To try positional requests and corrections in Play mode, select Scene in the demo or enable Scene Turns on the companion.",
                "离线对照只读取可见物体、距离和房间横坐标，不复用模型投票，不执行游戏动作。" +
                "要在运行中试试按位置指物或中途改口，请在示例里选择「场景理解」，或勾选同伴组件的 Scene Turns。"), MessageType.Info);
            using (new EditorGUI.DisabledScope(actor == null))
                if (GUILayout.Button(T("Compare four policies", "对比四种判断"))) Try(() => Compare(Snapshot.From(actor, line)));
            if (trace != null)
            {
                GUILayout.Label(trace.input, EditorStyles.wordWrappedLabel);
                EditorGUILayout.LabelField(T("Standard", "标准"), trace.standard, EditorStyles.wordWrappedLabel);
                EditorGUILayout.LabelField(T("Scoped", "分句"), trace.scoped, EditorStyles.wordWrappedLabel);
                EditorGUILayout.LabelField(T("Grounded", "意图与现场"), trace.grounded, EditorStyles.wordWrappedLabel);
                EditorGUILayout.LabelField(T("Scene", "场景理解"), trace.scene, EditorStyles.wordWrappedLabel);
            }
            EditorGUILayout.BeginHorizontal();
            if (GUILayout.Button(T("Open JSON", "导入 JSON"))) Try(LoadTrace);
            using (new EditorGUI.DisabledScope(trace == null))
                if (GUILayout.Button(T("Save input + layout", "保存原句和布局"))) Try(SaveTrace);
            EditorGUILayout.EndHorizontal();
            if (!string.IsNullOrEmpty(warning)) EditorGUILayout.HelpBox(warning, MessageType.Warning);
            if (actor != null && Application.isPlaying)
            {
                EditorGUILayout.Space();
                EditorGUILayout.LabelField(T("Live room", "当前房间"), actor.Status);
                if (GUILayout.Button(T("Ask in play mode", "在运行中提问"))) actor.Submit(line);
                var t = actor.Current;
                if (t != null) GUILayout.Label($"{t.Route}  {t.TargetId}   {t.Reason}   {t.ReturnMs:F2} / {t.ElapsedMs:F2} ms   {t.Text}", EditorStyles.wordWrappedLabel);
                if (GUILayout.Button(T("Stop", "停下"))) actor.Stop();
            }
            EditorGUILayout.EndScrollView();
        }

        void OnInspectorUpdate() { if (Application.isPlaying) Repaint(); }

        void OnDisable() => verifying?.Cancel();

        // Explicit and read-only. Do not load a native plugin in edit mode.
        async void VerifyBundle()
        {
            if (verifying != null) return;
            var job = verifying = new CancellationTokenSource();
            bundleReport = "";
            bundleError = false;
            try
            {
                string root = Path.Combine(Application.streamingAssetsPath, "gamecue");
                var manifest = new FileInfo(Path.Combine(root, "bundle.json"));
                if (!manifest.Exists)
                {
                    bundleReport = T("Offline only. For model review add the Windows kit's Assets folder.",
                        "当前使用预写模式。要启用模型复核，请接入 Windows 开发包的 Assets 目录。");
                    return;
                }
                if (manifest.Length > 16384) throw new InvalidDataException("Manifest exceeds 16 KiB.");
                var pack = JsonUtility.FromJson<GameBundle>(File.ReadAllText(manifest.FullName));
                if (pack == null || pack.version != 1 || pack.runtime != "llama.cpp" || pack.storage != "sidecar" ||
                    pack.threads < 1 || pack.threads > 8 || string.IsNullOrEmpty(pack.intent?.file))
                    throw new InvalidDataException("Expected a GameCue sidecar with an intent model.");
                await pack.intent.VerifyAsync(root, job.Token);
                bool generate = !string.IsNullOrEmpty(pack.generate?.file);
                if (generate) await pack.generate.VerifyAsync(root, job.Token);
                if (!File.Exists(Path.Combine(Application.dataPath, "Plugins/x86_64/GameCueUnity.dll")))
                    throw new FileNotFoundException("Missing Assets/Plugins/x86_64/GameCueUnity.dll");
                bundleReport = (generate ? "Intent + Generate" : "Intent") + " · " + pack.threads +
                    T(" threads. Model hashes match. Test native loading in Play mode.",
                      " 线程。模型摘要匹配。请在运行模式下检查原生库加载。");
            }
            catch (OperationCanceledException) { bundleReport = T("Cancelled.", "校验已取消。"); }
            catch (Exception ex) { bundleError = true; bundleReport = ex.Message; }
            finally
            {
                verifying = null;
                job.Dispose();
                if (this != null) Repaint();
            }
        }

        void Try(Action action)
        {
            try { warning = ""; action(); }
            catch (Exception ex) when (!(ex is ExitGUIException)) { warning = ex.Message; }
        }

        void Compare(Snapshot next)
        {
            next.Compare();
            trace = next;
            line = trace.input;
        }

        void LoadTrace()
        {
            string path = EditorUtility.OpenFilePanel("GameCue", "", "json");
            if (path == "") return;
            if (new FileInfo(path).Length > 32768 || !path.EndsWith(".json", StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Expected a JSON trace under 32 KiB.");
            Compare(JsonUtility.FromJson<Snapshot>(File.ReadAllText(path)));
        }

        void SaveTrace()
        {
            string path = EditorUtility.SaveFilePanel("GameCue", "", "gamecue.local", "json");
            if (path == "") return;
            using (var output = new StreamWriter(new FileStream(path, FileMode.CreateNew, FileAccess.Write)))
                output.Write(JsonUtility.ToJson(trace, true));
        }
    }
}
