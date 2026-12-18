using System;
using System.IO;
using System.Threading.Tasks;
using LSM.GameAI;
using UnityEngine;
using UnityEngine.Rendering;
using Beat = LSM.GameAI.LanternDirector.Beat;

namespace GameCueSamples
{
    // A scene owns leases, not model state. The final release detaches the retiring worker first.
    internal sealed class LanternCast
    {
        static StoryQueue _shared;
        static string _folder, _digest;
        static int? _localPort;
        static int _users;
        static Task _shutdown;
        Task _privateShutdown;
        public StoryQueue Queue { get; private set; }

        public bool Acquire(string folder, string digest, bool isolated) =>
            Acquire(folder, digest, null, isolated);

        public bool AcquireLocal(int port, string model, bool isolated) =>
            Acquire(null, model, port, isolated);

        bool Acquire(string folder, string digest, int? port, bool isolated)
        {
            if (Queue != null) return false;
            StoryQueue Create(Task after) => port.HasValue
                ? new StoryQueue(port.Value, digest, after) : new StoryQueue(folder, digest, after);
            if (isolated)
            {
                Queue = Create(_privateShutdown);
                return true;
            }
            if (_shared == null)
            {
                _folder = folder;
                _digest = digest;
                _localPort = port;
                _shared = Create(_shutdown);
            }
            if (_folder != folder || _digest != digest || _localPort != port) return false;
            ++_users;
            Queue = _shared;
            return true;
        }

        public Task Release()
        {
            var queue = Queue;
            Queue = null;
            if (queue == null) return Task.CompletedTask;
            if (queue != _shared) return _privateShutdown = queue.CloseAsync();
            if (--_users != 0) return Task.CompletedTask;
            _shared = null;
            _folder = _digest = null;
            _localPort = null;
            return _shutdown = queue.CloseAsync();
        }
    }

    /// <summary>The four authored readings in Lantern Lane, also available from the component menu.</summary>
    public static class LanternLines
    {
        // Save schema. Keep this order identical to the four Godot readings.
        public static string[] Moments => new[] { "explain/emphatic", "welcome/calm", "listen/quiet", "new_clue/excited" };

        public static Beat ExplainBell(string actor) =>
            new Beat(actor, "shop", "lost_property", "explain", "emphatic", .87f, .4f, .14f, .68f, .82f);
        public static Beat WelcomeVisitor(string actor) =>
            new Beat(actor, "shop", "first_visit", "welcome", "calm", .38f, .43f, .35f, .12f, .55f);
        public static Beat ListenAtDoor(string actor) =>
            new Beat(actor, "shop", "keep_quiet", "listen", "quiet", .24f, .2f, .54f, .6f, .23f);
        public static Beat RevealClue(string actor) =>
            new Beat(actor, "shop", "lost_property", "new_clue", "excited", 1f, .7f, .08f, .76f, .98f);
    }

    // Retain an actor on re-enable only while its original save and retention policy still match.
    internal sealed class LanternSlot
    {
        readonly string _world, _save;
        public LanternDirector Actor { get; }

        public LanternSlot(string world, string save, string speaker, string[] traits, int seed, bool weekly)
        {
            _world = world;
            _save = save;
            Actor = new LanternDirector(world, save, speaker, traits, seed, LanternLines.Moments, weekly);
        }

        public bool Matches(string world, string save, string speaker, bool weekly) =>
            _world == world && _save == save && Actor.Actor == speaker && Actor.WeeklyTrendsEnabled == weekly;
    }

    // An exclusive channel. If animation or another script takes over, leave its value intact.
    internal struct LanternBlend
    {
        float _neutral, _last;
        public bool Owned { get; private set; }

        public bool TryApply(float current, float weight, out float value)
        {
            value = current;
            if (Owned && current != _last || !(current >= 0 && current <= 100 && weight > 0 && weight <= 1))
            {
                Owned = false;
                return false;
            }
            if (!Owned) _neutral = current;
            if (_neutral >= 100) return false;
            Owned = true;
            value = _last = _neutral + (100 - _neutral) * weight;
            return true;
        }

        public bool Contributes(float current) =>
            Owned && current == _last && _last - _neutral > 100 * LanternDirector.VisibleWeight;

        public bool Unchanged(float initial, float current) =>
            !Owned && initial >= 0 && initial < 100 && current == initial;

        public bool TryRestore(float current, out float value)
        {
            bool restore = Owned && current == _last;
            value = restore ? _neutral : current;
            Owned = false;
            return restore;
        }
    }

    // Keep this decision independent of native camera objects so Mono can exercise both receipt paths.
    internal static class LanternView
    {
        public static bool Pending(bool hostOnly, int beat, int sample, int frame, LanternDirector.Phase status) =>
            !hostOnly && beat != 0 && sample == frame &&
            (status == LanternDirector.Phase.Lifting || status == LanternDirector.Phase.AwaitingStill);

        public static bool Accepts(int player, int drawing, CameraType kind, bool active,
            bool texture, int display, int mask, int layer, Rect pixels, int width, int height) =>
            player != 0 && player == drawing && kind == CameraType.Game && active &&
            !texture && display == 0 && (mask & (1 << layer)) != 0 &&
            pixels.width >= 1 && pixels.height >= 1 && pixels.x >= 0 && pixels.y >= 0 &&
            pixels.xMax <= width && pixels.yMax <= height;
    }

    /// <summary>Attach beside a SkinnedMeshRenderer with a dedicated additive IndexRaise shape.</summary>
    [DisallowMultipleComponent]
    [AddComponentMenu("GameCue/Lantern Lane Finger")]
    public sealed class GameCueLantern : MonoBehaviour
    {
        public const string WorkerSha256 = "5762f14f6b56dea77043cc6dc40983cd87a1bbf78a5993b0fec6aae5b9096ef2";

        [Header("Actor and save scope (set before first enable)")]
        [SerializeField] string world = "lantern_lane";
        [SerializeField] string saveSlot = "counter";
        [SerializeField] string speaker = "ling";
        [SerializeField] string[] traits = { "expressive" };
        [SerializeField] int seed = 17;
        [Tooltip("Remember up to eight weeks of visible responses by beat and tone.")]
        [SerializeField] bool rememberWeekly = true;
        [Header("Optional background advice")]
        [Tooltip("Disable before enabling this component to run without any provider.")]
        [SerializeField] bool backgroundAdvice = true;
        [Tooltip("Use a private queue. For the bundled model this also starts a separate worker process.")]
        [SerializeField] bool privateWorker = false;
        [Header("Exclusive blend shape on this object")]
        [Tooltip("Author a complete index lift at 100. Keep this channel free of animation curves.")]
        [SerializeField] string shapeName = "IndexRaise";

        [Header("Player visibility receipts")]
        [Tooltip("Player's Game camera on the primary display. Leave empty for a single active MainCamera.")]
        [SerializeField] Camera gameView = null;
        [Tooltip("Disable automatic receipts. The host must confirm the actual player-visible lift or still frame.")]
        [SerializeField] bool hostConfirmationOnly = false;

        /// <summary>Optional automatic witness. Assign null to follow a unique, active MainCamera.</summary>
        public Camera GameView { get => gameView; set => gameView = value; }
        /// <summary>Only explicit host calls to ConfirmVisible and ConfirmStill may credit a beat.</summary>
        public bool HostConfirmationOnly { get => hostConfirmationOnly; set => hostConfirmationOnly = value; }

        LanternSlot _slot;
        LanternDirector _actor => _slot?.Actor;
        bool MatchingSlot => _slot != null && _slot.Matches(world, saveSlot, speaker, rememberWeekly);
        readonly LanternCast _cast = new LanternCast();
        int? _localPort;
        string _localModel;
        SkinnedMeshRenderer _rig;
        Mesh _mesh;
        string _shape, _startup = "";
        int _channel, _frame, _appliedBeat;
        long _clock;
        float _neutralAtStart;
        LanternBlend _blend;
        bool _paused, _allowed = true;

        // Fixed-step callbacks can expose a slightly earlier clock than the last rendered frame.
        long Now => _clock = Math.Max(_clock, (long)(Time.timeAsDouble * 1000.0));
        public string Speaker => _actor?.Actor ?? speaker;
        public int ActiveBeat => _actor?.ActiveBeat ?? 0;
        public LanternDirector.Phase Status => _actor?.Status ?? LanternDirector.Phase.Idle;
        public float Weight => _actor?.Weight ?? 0;
        public long ReplyMs => _actor?.ReplyMs ?? -1;
        public bool RigReady => shapeName == _shape && SameChannel();
        public bool WorkerReady => _cast.Queue != null && _cast.Queue.Ready;
        public bool WeeklyTrendsEnabled => MatchingSlot && _actor.WeeklyTrendsEnabled;
        public int WeeklyReceipts => MatchingSlot ? _actor.WeeklyReceipts : 0;
        public int QueuePosition => _actor?.QueuePosition ?? 0;
        public string Error => _startup.Length != 0 ? _startup :
            _cast.Queue != null && _cast.Queue.Error.Length != 0 ? _cast.Queue.Error : _actor?.Error ?? "";

        public bool AllowGestures
        {
            get => _allowed;
            set { _allowed = value; if (!value) Stop(); }
        }

        /// <summary>Explicit, nonpersistent opt-in before enabling. Configuration is checked at launch.</summary>
        public bool UseLocalStory(int port, string model)
        {
            if (isActiveAndEnabled || _cast.Queue != null) return false;
            _localPort = port;
            _localModel = model;
            return true;
        }

        public bool UseBundledStory()
        {
            if (isActiveAndEnabled || _cast.Queue != null) return false;
            _localPort = null;
            _localModel = null;
            return true;
        }

        void OnEnable()
        {
            _startup = "";
            _paused = false;
            try
            {
                if (!MatchingSlot)
                {
                    _actor?.Stop();
                    _slot = null;
                    _slot = new LanternSlot(world, saveSlot, speaker, traits, seed, rememberWeekly);
                }
            }
            catch (ArgumentException) { _startup = "scope_or_traits"; return; }
            _rig = GetComponent<SkinnedMeshRenderer>();
            if (!Bind()) { _startup = "rig"; return; }
            if (!backgroundAdvice) { _startup = "disabled"; return; }
#if UNITY_EDITOR_WIN || (UNITY_STANDALONE_WIN && !UNITY_EDITOR)
            if (_localPort.HasValue)
            {
                if (!_cast.AcquireLocal(_localPort.Value, _localModel, privateWorker)) _startup = "model_scope";
                return;
            }
            string folder = Path.Combine(Path.GetDirectoryName(Application.dataPath), "GameCueStory");
            if (!_cast.Acquire(folder, WorkerSha256, privateWorker)) _startup = "model_scope";
#else
            _startup = "platform";
#endif
        }

        bool Bind()
        {
            _mesh = _rig ? _rig.sharedMesh : null;
            _shape = shapeName;
            _channel = _mesh && !string.IsNullOrEmpty(_shape) ? _mesh.GetBlendShapeIndex(_shape) : -1;
            return _channel >= 0;
        }

        bool SameChannel() => _rig && _mesh && _rig.sharedMesh == _mesh && _channel >= 0 &&
            _channel < _mesh.blendShapeCount && _mesh.GetBlendShapeIndex(_shape) == _channel;

        bool CanAct() => _allowed && MatchingSlot && backgroundAdvice && !_paused && Time.timeScale > 0 &&
            (Application.isEditor || Application.isFocused) && isActiveAndEnabled && RigReady &&
            _rig.enabled && !_rig.forceRenderingOff &&
            _rig.shadowCastingMode != ShadowCastingMode.ShadowsOnly;

        void Restore()
        {
            _appliedBeat = 0;
            if (!_blend.Owned) return;
            if (SameChannel() && _blend.TryRestore(_rig.GetBlendShapeWeight(_channel), out float value))
                _rig.SetBlendShapeWeight(_channel, value);
            _blend = default;
        }

        /// <summary>Call from the dialogue system at line start, including changes of speaker.</summary>
        public int Speak(Beat line)
        {
            if (!Application.isPlaying || _actor == null) return 0;
            Restore();
            bool permitted = isActiveAndEnabled && Bind() && CanAct();
            if (permitted) _neutralAtStart = _rig.GetBlendShapeWeight(_channel);
            return _actor.SpeakQueued(Now, _cast.Queue, line, permitted);
        }

        public void EndLine(int handle)
        {
            if (_actor != null && _actor.EndLine(handle)) Restore();
        }

        [ContextMenu("Stop gesture")]
        public void Stop()
        {
            _actor?.Stop();
            Restore();
        }

        void LateUpdate()
        {
            if (ActiveBeat == 0) return;
            float weight = _actor.Tick(Now, CanAct());
            if (weight <= 0)
            {
                Restore();
                if (Status == LanternDirector.Phase.AwaitingStill)
                {
                    _frame = Time.frameCount;
                    _appliedBeat = ActiveBeat;
                }
                return;
            }
            if (!_blend.TryApply(_rig.GetBlendShapeWeight(_channel), weight, out float value))
            {
                Stop();
                return;
            }
            _rig.SetBlendShapeWeight(_channel, value);
            _frame = Time.frameCount;
            _appliedBeat = ActiveBeat;
        }

        // Never promote an auxiliary camera when a deliberately assigned view is disabled or destroyed.
        readonly Plane[] _viewPlanes = new Plane[6];
        Camera[] _views = Array.Empty<Camera>();

        Camera PlayerView(Camera drawing)
        {
            // Unity can represent an empty Inspector slot with a zero-ID wrapper. A destroyed
            // assigned camera retains its identity and must fail the live-object check below.
            if (!ReferenceEquals(gameView, null) && gameView.GetInstanceID() != 0) return gameView;
            var main = Camera.main;
            if (!main || main != drawing) return null;
            int count = Camera.allCamerasCount;
            if (count <= 1) return main;
            // Camera.main alone can pick an arbitrary player in a split-screen scene.
            if (_views.Length < count) _views = new Camera[count];
            int active = Camera.GetAllCameras(_views);
            bool ambiguous = false;
            for (int i = 0; i < active; ++i)
            {
                var view = _views[i];
                _views[i] = null;
                if (view && view != main && view.isActiveAndEnabled && view.CompareTag("MainCamera"))
                    ambiguous = true;
            }
            return ambiguous ? null : main;
        }

        // A render callback can also be issued for a shadow caster or an off-screen view.
        void OnWillRenderObject()
        {
            if (!LanternView.Pending(hostConfirmationOnly, _appliedBeat, _frame, Time.frameCount, Status)) return;
            var camera = Camera.current;
            if (!camera || !_rig) return;
            var player = PlayerView(camera);
            if (!player || !LanternView.Accepts(player.GetInstanceID(), camera.GetInstanceID(),
                camera.cameraType, camera.isActiveAndEnabled, camera.targetTexture || camera.activeTexture,
                camera.targetDisplay, camera.cullingMask, _rig.gameObject.layer,
                camera.pixelRect, Screen.width, Screen.height)) return;
            GeometryUtility.CalculateFrustumPlanes(camera, _viewPlanes);
            if (!GeometryUtility.TestPlanesAABB(_viewPlanes, _rig.bounds)) return;
            if (Status == LanternDirector.Phase.AwaitingStill) ConfirmStill(_appliedBeat);
            else ConfirmVisible(_appliedBeat);
        }

        /// <summary>Host witness after LateUpdate. Pass the original handle only if the lift reached the player.</summary>
        public bool ConfirmVisible(int handle)
        {
            if (handle == 0 || handle != _appliedBeat || _frame != Time.frameCount || !CanAct() ||
                !_blend.Contributes(_rig.GetBlendShapeWeight(_channel))) return false;
            return _actor.ConfirmVisible(handle, Now);
        }

        /// <summary>A visible speaking frame with an unchanged channel and an explicit model zero.</summary>
        public bool ConfirmStill(int handle)
        {
            if (handle == 0 || handle != _appliedBeat || _frame != Time.frameCount || !CanAct() ||
                !_blend.Unchanged(_neutralAtStart, _rig.GetBlendShapeWeight(_channel))) return false;
            return _actor.ConfirmStill(handle, Now);
        }

        public string ExportMemory() { Stop(); return MatchingSlot ? _actor.ExportMemory(Now) : ""; }
        public bool ImportMemory(string snapshot) { Stop(); return MatchingSlot && _actor.ImportMemory(snapshot, Now); }
        public bool ClearMemory() { Stop(); return MatchingSlot && _actor.ClearMemory(Now); }
        public string MemorySummary() => MatchingSlot ? _actor.MemorySummary() : "";

        void OnApplicationFocus(bool focused) { if (!focused) Stop(); }
        void OnApplicationPause(bool paused) { _paused = paused; if (paused) Stop(); }
        void OnDisable()
        {
            Stop();
            _ = _cast.Release();
        }

        [ContextMenu("Read/Explain the bell")]
        public void ExplainBell() => Speak(LanternLines.ExplainBell(Speaker));
        [ContextMenu("Read/Welcome a visitor")]
        public void WelcomeVisitor() => Speak(LanternLines.WelcomeVisitor(Speaker));
        [ContextMenu("Read/Listen at the door")]
        public void ListenAtDoor() => Speak(LanternLines.ListenAtDoor(Speaker));
        [ContextMenu("Read/Reveal a clue")]
        public void RevealClue() => Speak(LanternLines.RevealClue(Speaker));
        [ContextMenu("Print gesture status")]
        public void PrintStatus() => Debug.Log(
            $"GameCue {Status} | rig={RigReady} worker={WorkerReady} private={privateWorker} " +
            $"queue={QueuePosition} reply_ms={ReplyMs} weight={Weight:F3} weekly={WeeklyReceipts} error={Error}", this);
    }
}
