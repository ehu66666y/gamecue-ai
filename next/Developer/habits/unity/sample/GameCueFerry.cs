using System;
using LSM.GameAI;
using UnityEngine;
using UnityEngine.Rendering;
using Frame = LSM.GameAI.GestureDirection.Frame;
using Ticket = LSM.GameAI.StoryAdvisor.Ticket;

namespace GameCueSamples
{
    /// <summary>Optional local-rotation layer on a skinned character. No process, file or network access.</summary>
    [DisallowMultipleComponent]
    [AddComponentMenu("GameCue/Ferry gestures")]
    public sealed class GameCueFerry : MonoBehaviour
    {
        [Header("Set before Play Mode")]
        [SerializeField] string world = "cloud_river";
        [SerializeField] string saveSlot = "pier";
        [SerializeField] string speaker = "guide";
        [Tooltip("Import a copy of studio.gch as studio.txt.")]
        [SerializeField] TextAsset profile = null;
        [Tooltip("Allow repeats after the advisor cooldown. The studio profile still caps consecutive nods.")]
        [SerializeField] bool allowRepeat = false;
        [Header("Attach to the SkinnedMeshRenderer seen by this camera")]
        [SerializeField] Camera gameView = null;
        [Tooltip("Optional on Humanoid. Otherwise assign both skin bones.")]
        [SerializeField] Transform head = null;
        [SerializeField] Transform indexProximal = null;
        [Header("Local axes and signed angles at full weight")]
        [SerializeField] Vector3 nodAxis = Vector3.right;
        [SerializeField, Range(-30, 30)] float nodDegrees = 7;
        [SerializeField] Vector3 liftAxis = Vector3.forward;
        [SerializeField, Range(-30, 30)] float liftDegrees = -19;

        FerryMotion _motion;
        string _world, _slot, _speaker;
        TextAsset _profile;
        bool _repeat, _paused, _allowed = true;
        long _clock;
        SkinnedMeshRenderer _skin;
        Mesh _mesh;
        Transform _head, _index, _joint;
        FerryRotation _rotation;

        // FixedUpdate may report a slightly earlier time than the last rendered frame.
        long Now => _clock = Math.Max(_clock, (long)(Time.timeAsDouble * 1000));
        bool SameActor => _motion != null && world == _world && saveSlot == _slot && speaker == _speaker &&
            profile && profile == _profile && allowRepeat == _repeat;

        public bool Ready => SameActor && _motion.Ready;
        public string Speaker => _speaker;
        public Ticket Line => _motion?.Line;
        public string StartError { get; private set; } = "";
        public string Status => SameActor ? _motion.Status : "check_profile_or_scope";
        public string Gesture => _motion?.Gesture ?? "";
        public float Weight => _motion?.Weight ?? 0;
        public string[] Played => Ready ? _motion.Played : Array.Empty<string>();
        public Camera GameView => gameView;

        public bool AllowGestures
        {
            get => _allowed;
            set { _allowed = value; if (!value) Interrupt(); }
        }

        void OnEnable()
        {
            if (!Application.isPlaying || _motion != null || !profile) return;
            _world = world;
            _slot = saveSlot;
            _speaker = speaker;
            _profile = profile;
            _repeat = allowRepeat;
            _motion = new FerryMotion(world, saveSlot, speaker, profile.text, allowRepeat);
        }

        // Resolve optional Humanoid targets once per new line. Generic rigs use explicit transforms.
        string Bind()
        {
            _skin = GetComponent<SkinnedMeshRenderer>();
            _mesh = _skin ? _skin.sharedMesh : null;
            if (!_mesh) return "Attach to the character's SkinnedMeshRenderer with its mesh.";
            if (!gameView || gameView.cameraType != CameraType.Game) return "Assign a Game camera.";
            _head = head;
            _index = indexProximal;
            if (!_head || !_index)
            {
                var animator = GetComponentInParent<Animator>();
                if (!animator || !animator.isInitialized || !animator.isHuman)
                    return "Assign both skin bones or use an initialized Humanoid Animator.";
                if (!_head) _head = animator.GetBoneTransform(HumanBodyBones.Head);
                if (!_index) _index = animator.GetBoneTransform(HumanBodyBones.RightIndexProximal);
            }
            if (!_head || !_index || _head == _index || _head == _skin.rootBone || _index == _skin.rootBone)
                return "Assign two distinct non-root bones for the head and index finger.";
            if (!FerryRotation.Valid(nodAxis, nodDegrees) || !FerryRotation.Valid(liftAxis, liftDegrees))
                return "Use nonzero axes and signed angles of 0.2 to 30 degrees.";
            var bones = _skin.bones;
            return Array.IndexOf(bones, _head) >= 0 && Array.IndexOf(bones, _index) >= 0
                ? "" : "Both bones must be bound to this skin.";
        }

        bool CanAct() => Application.isPlaying && isActiveAndEnabled && Ready && _allowed && !_paused &&
            Time.timeScale > 0 && (Application.isEditor || Application.isFocused) &&
            gameView && gameView.isActiveAndEnabled && gameView.cameraType == CameraType.Game &&
            (gameView.cullingMask & (1 << gameObject.layer)) != 0 &&
            _head && _index && _skin && _skin.enabled && !_skin.forceRenderingOff &&
            _skin.shadowCastingMode != ShadowCastingMode.ShadowsOnly && _mesh && _skin.sharedMesh == _mesh;

        /// <summary>Borrow a ready worker. A new line always replaces the old one, even on a skip.</summary>
        public Ticket Begin(StoryWorker worker, Frame frame, FerryDelivery delivery)
        {
            Interrupt();
            StartError = !Ready ? "Check the profile, actor scope and save." :
                !delivery.Valid ? "Check delivery parameters." : Bind();
            if (StartError == "" && !CanAct()) StartError = "Check permission, pause, camera and renderer.";
            if (StartError != "") return null;
            return _motion.Begin(worker, Now, frame, delivery);
        }

        /// <summary>Send current dialogue facts before LateUpdate and on any intervening change.</summary>
        public bool UpdateLine(Ticket line, Frame frame)
        {
            if (line == null || line != Line) return false;
            if (CanAct() && _motion.UpdateLine(line, frame)) return true;
            Interrupt();
            return false;
        }

        public void EndLine(Ticket line)
        {
            if (line != null && line == Line) Interrupt();
        }

        public void Interrupt()
        {
            _motion?.Interrupt();
            Release();
        }

        void Release()
        {
            if (_joint && _rotation.Release(_joint.localRotation, out var original))
                _joint.localRotation = original;
            _rotation = default;
            _joint = null;
        }

        // Undo our own previous offset before the next normal Animator evaluation, including
        // on unkeyed joints. Re-read the new base in LateUpdate. Never accumulate frame deltas.
        void Update() => Release();

        void LateUpdate()
        {
            if (Line == null) return;
            if (!CanAct()) { Interrupt(); return; }
            float weight = _motion.Tick(Now, Time.frameCount);
            if (weight <= 0) return;
            bool nod = Gesture == FerryMotion.Nod;
            if (!nod && Gesture != FerryMotion.Finger) { Interrupt(); return; }
            var joint = nod ? _head : _index;
            var before = joint.localRotation;
            if (!FerryRotation.TryPose(before, nod ? nodAxis : liftAxis, nod ? nodDegrees : liftDegrees,
                weight, out var pose)) { Interrupt(); return; }
            joint.localRotation = pose;
            _joint = joint;
            _rotation.Record(before, joint.localRotation);
        }

#if UNITY_EDITOR
        // Inspector rehearsal only. A draw callback alone cannot prove a joint was on screen.
        Ticket _drawnLine;
        int _drawnFrame;
        public bool RehearsalDrawn => Line != null && Line == _drawnLine && _drawnFrame == Time.frameCount;

        void OnWillRenderObject()
        {
            if (Line == null || Camera.current != gameView || !_joint ||
                !_rotation.Contributes(_joint.localRotation)) return;
            _drawnLine = Line;
            _drawnFrame = Time.frameCount;
        }
#endif

        /// <summary>Only from a host callback confirming this joint actually contributed to the view.
        /// Use the ticket and frame captured for that draw, never a newly looked-up line.</summary>
        public bool ConfirmVisible(Ticket line, int renderedFrame, Camera camera)
        {
            if (line == null || line != Line || renderedFrame != Time.frameCount || camera != gameView ||
                Status != "playing") return false;
            if (!CanAct()) { Interrupt(); return false; }
            bool contributed = _joint && _rotation.Contributes(_joint.localRotation) &&
                Array.IndexOf(_skin.bones, _joint) >= 0;
            bool ok = _motion.ConfirmVisible(line, renderedFrame, contributed);
            if (Line == null) Release();
            return ok;
        }

        public string Capture(long checkpoint) => Ready ? _motion.Capture(Now, checkpoint) : "";

        public bool Restore(string snapshot, long expectedCheckpoint)
        {
            Interrupt();
            return SameActor && _motion.Restore(snapshot, Now, expectedCheckpoint);
        }

        void OnApplicationPause(bool paused) { _paused = paused; if (paused) Interrupt(); }
        void OnApplicationFocus(bool focused) { if (!focused) Interrupt(); }
        void OnDisable() => Interrupt();
    }
}
