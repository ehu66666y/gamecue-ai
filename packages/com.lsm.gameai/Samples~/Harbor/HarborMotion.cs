using System;
using System.Collections.Generic;
using UnityEngine;

namespace LSM.GameAI.Samples
{
    // Attach to the NPC root. Assign distinct local-axis pivots below it, or a dedicated blink shape.
    // Configure while disabled. Each enable takes a fresh catalog snapshot and advances the revision.
    [DisallowMultipleComponent]
    [DefaultExecutionOrder(-100)]
    public sealed class HarborMotion : MonoBehaviour
    {
        [SerializeField] private string actorId = "cen";
        [SerializeField] private Transform leftEye = null, rightEye = null, head = null, spine = null;
        [SerializeField] private SkinnedMeshRenderer face = null;
        [SerializeField] private string blinkShape = "Blink";
        [Tooltip("Game-owned intensity and timing. The model selects an ID only.")]
        [SerializeField] private MicroMotionIntent[] intents =
        {
            Intent("look.pier", "gaze", .85f, 95, 320, 210),
            Intent("look.inn", "gaze", -.7f, 110, 260, 195),
            Intent("ack", "nod", .95f, 140, 32, 225),
            Intent("listen", "shift", .8f, 290, 410, 360),
            Intent("blink", "blink", 1f, 60, 20, 115),
            Intent("inhale", "breath", .9f, 680, 85, 950)
        };
        [Tooltip("First matching rule wins. Delays are relative to the event. Clear to accept direct cues only.")]
        [SerializeField] private MotionReaction[] reactions =
        {
            new MotionReaction
            {
                eventId = "encounter", require = new[] { "friendly" }, exclude = new[] { "busy" },
                cooldownMs = 1500, repeat = "ignore",
                beats = new[] { Beat("ack", 0), Beat("blink", 115), Beat("inhale", 310) }
            },
            new MotionReaction
            {
                eventId = "mood", require = new[] { "wary" }, exclude = new[] { "relaxed" },
                cooldownMs = 900, repeat = "replace",
                beats = new[] { Beat("look.pier", 0), Beat("listen", 170) }
            }
        };

        private static MotionBeat Beat(string id, int delay) => new MotionBeat { intentId = id, delayMs = delay };

        private static MicroMotionIntent Intent(string id, string channel, float amount, int attack, int hold, int release)
            => new MicroMotionIntent { id = id, channel = channel, amount = amount, attackMs = attack,
                holdMs = hold, releaseMs = release, validForMs = 850, priority = 1 };

        private MicroMotionMixer _mixer;
        private MotionPersonality _personality;
        private Joint _left, _right, _head, _spine;
        private SkinnedMeshRenderer _face;
        private Mesh _mesh;
        private string _shape;
        private int _blinkIndex = -1;
        private float _closed, _baseWeight, _writtenWeight;
        private bool _blinking;
        private int _issued;

        public string ActorId => _mixer?.ActorId ?? actorId;
        public int Revision { get; private set; }
        public static long NowMs => (long)(Time.realtimeSinceStartupAsDouble * 1000d);

        private void OnEnable()
        {
            try
            {
                if (Revision == int.MaxValue) throw new ArgumentException("Motion revisions exhausted.");
                var joints = new HashSet<Transform>();
                foreach (var bone in new[] { leftEye, rightEye, head, spine })
                    if (bone && (bone == transform || !bone.IsChildOf(transform) || !joints.Add(bone)))
                        throw new ArgumentException("Assign distinct child pivots on this actor.");
                if ((leftEye == null) != (rightEye == null))
                    throw new ArgumentException("Assign both eyes or leave both unassigned.");
                _left = new Joint(leftEye);
                _right = new Joint(rightEye);
                _head = new Joint(head);
                _spine = new Joint(spine);
                var channels = new List<string>(5);
                if (leftEye || head) channels.Add("gaze");
                if (head) channels.Add("nod");
                if (spine) { channels.Add("shift"); channels.Add("breath"); }
                _face = face;
                if (_face)
                {
                    _mesh = _face.sharedMesh;
                    _shape = blinkShape;
                    if (!_face.transform.IsChildOf(transform) || !_mesh || string.IsNullOrWhiteSpace(_shape) ||
                        (_blinkIndex = _mesh.GetBlendShapeIndex(_shape)) < 0)
                        throw new ArgumentException("Assign a blink shape on this actor's face mesh.");
                    int last = _mesh.GetBlendShapeFrameCount(_blinkIndex) - 1;
                    _closed = last < 0 ? 0f : _mesh.GetBlendShapeFrameWeight(_blinkIndex, last);
                    if (!(_closed > 0f) || float.IsInfinity(_closed))
                        throw new ArgumentException("The blink shape needs a positive closed frame.");
                    channels.Add("blink");
                }
                if (channels.Count == 0) throw new ArgumentException("Assign at least one motion channel.");
                _mixer = new MicroMotionMixer(actorId, ++Revision, intents, channels.ToArray());
                if (reactions != null && reactions.Length > 0)
                    _personality = new MotionPersonality(_mixer, reactions);
                _issued = 0;
            }
            catch (ArgumentException error)
            {
                Debug.LogWarning(error.Message, this);
                enabled = false;
            }
        }

        // Call on the main thread BEFORE asking the model. Fill only cue.intentId from the reply.
        public MicroMotionCue Begin()
        {
            if (!Ready()) return null;
            // Due reaction beats and incoming model cues share the actor's accepted sequence.
            _issued = Math.Max(_issued, _mixer.LastSequence);
            if (_issued == int.MaxValue) return null;
            return new MicroMotionCue { actorId = ActorId, revision = Revision, sequence = ++_issued, issuedMs = NowMs };
        }

        public bool TryOffer(MicroMotionCue cue)
        {
            if (!Ready() || !_mixer.TryOffer(cue, NowMs)) return false;
            _issued = Math.Max(_issued, cue.sequence);
            return true;
        }

        public bool Trigger(string eventId, string[] tags, int revision) =>
            Ready() && _personality != null && _personality.Trigger(eventId, tags, revision, NowMs);

        public void ResetMotion()
        {
            Restore();
            _issued = 0;
            if (_mixer == null) return;
            if (Revision == int.MaxValue) { enabled = false; return; }
            ++Revision;
            if (!(_personality?.Reset(Revision) ?? _mixer.Reset(Revision))) enabled = false;
        }

        private void OnDisable()
        {
            Restore();
            _personality = null;
            _mixer = null;
            _face = null;
            _mesh = null;
            _blinkIndex = -1;
        }

        private bool SameShape() => _face && _mesh && _face.sharedMesh == _mesh &&
            _blinkIndex >= 0 && _mesh.GetBlendShapeIndex(_shape) == _blinkIndex;

        private bool Ready()
        {
            if (!isActiveAndEnabled || _mixer == null) return false;
            var root = transform;
            if (actorId == ActorId && _left.Matches(leftEye, root) && _right.Matches(rightEye, root) &&
                _head.Matches(head, root) && _spine.Matches(spine, root) &&
                (_blinkIndex < 0 ? !face : face == _face && blinkShape == _shape && SameShape() &&
                    _face.transform.IsChildOf(root))) return true;
            enabled = false; // Do not drive a replaced or reparented rig with the old actor's cue.
            return false;
        }

        // Remove only our own last write before animation evaluates, even on unkeyed bones.
        private void Update() => Restore();

        private void Restore()
        {
            _left.Restore();
            _right.Restore();
            _head.Restore();
            _spine.Restore();
            if (_blinking && SameShape() && _face.GetBlendShapeWeight(_blinkIndex) == _writtenWeight)
                _face.SetBlendShapeWeight(_blinkIndex, _baseWeight);
            _blinking = false;
        }

        private void LateUpdate()
        {
            if (!Ready()) return;
            long now = NowMs;
            var frame = _personality != null ? _personality.Sample(now) : _mixer.Sample(now);
            _left.Apply(0f, frame.gaze * 5f, 0f);
            _right.Apply(0f, frame.gaze * 5f, 0f);
            _head.Apply(frame.nod * 3.5f, frame.gaze * 2f, 0f);
            _spine.Apply(-frame.breath * .8f, 0f, frame.shift * 1.5f);
            if (frame.blink <= 0f || _blinkIndex < 0) return;
            _baseWeight = _face.GetBlendShapeWeight(_blinkIndex);
            if (!(_baseWeight >= 0f && _baseWeight < _closed)) return;
            _face.SetBlendShapeWeight(_blinkIndex, Mathf.Lerp(_baseWeight, _closed, frame.blink));
            _writtenWeight = _face.GetBlendShapeWeight(_blinkIndex);
            _blinking = true;
        }

        private struct Joint
        {
            private readonly Transform _bone;
            private Quaternion _base, _written;
            private bool _active;

            public Joint(Transform bone) { this = default; _bone = bone ? bone : null; }

            public bool Matches(Transform target, Transform root) => ReferenceEquals(_bone, null) ?
                !target : _bone && _bone == target && _bone.IsChildOf(root);

            public void Apply(float pitch, float yaw, float roll)
            {
                if (!_bone || (pitch == 0f && yaw == 0f && roll == 0f)) return;
                _base = _bone.localRotation;
                _bone.localRotation = _base * Quaternion.Euler(pitch, yaw, roll);
                _written = _bone.localRotation;
                _active = true;
            }

            public void Restore()
            {
                // Exact component equality avoids replacing a nearby pose written by the Animator or IK.
                if (_active && _bone && _bone.localRotation.Equals(_written)) _bone.localRotation = _base;
                _active = false;
            }
        }
    }
}
