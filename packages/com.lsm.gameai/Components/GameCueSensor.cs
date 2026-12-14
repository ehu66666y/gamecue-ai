using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace LSM.GameAI.Unity
{
    // Place at eye height. Its +Z axis is forward. Call after the host synchronizes physics.
    [DisallowMultipleComponent, AddComponentMenu("GameCue AI/Perception Sensor")]
    public sealed class GameCueSensor : MonoBehaviour
    {
        public float sightRange = 10;
        [Range(1, 360)] public float fieldOfView = 120;
        public float hearingRange = 15, proximityRange = 1;
        [Tooltip("Blocker layers only. Exclude the actor and interaction points.")]
        public LayerMask occluders = 1;
        readonly Collider[] inside = new Collider[1];
        PerceptionCone cone;

        static bool Radius(float value) => value >= 0 && value < float.PositiveInfinity;
        static bool Finite(Vector3 point) => Radius(Math.Abs(point.x)) && Radius(Math.Abs(point.y)) &&
            Radius(Math.Abs(point.z));

        bool Ready()
        {
            if (!isActiveAndEnabled || !Radius(sightRange) || !Radius(hearingRange) || !Radius(proximityRange) ||
                !(fieldOfView > 0 && fieldOfView <= 360) || !Finite(transform.position)) return false;
            if (cone == null || cone.SightRange != sightRange || cone.FieldOfView != fieldOfView ||
                cone.HearingRange != hearingRange || cone.ProximityRange != proximityRange)
                cone = new PerceptionCone(sightRange, fieldOfView, hearingRange, proximityRange);
            return true;
        }

        bool Local(Vector3 source, float range, out Vector3 local, out bool blocked)
        {
            blocked = false;
            local = Vector3.zero;
            if (!Ready() || !Finite(source) || range <= 0) return false;
            Vector3 origin = transform.position;
            Vector3 offset = source - origin;
            float distance = offset.magnitude;
            if (!(distance <= range)) return false;
            local = transform.InverseTransformDirection(offset);
            if (!Finite(local)) return false;
            if (occluders.value == 0) return true;
            var physics = gameObject.scene.GetPhysicsScene();
            if (!physics.IsValid()) return false;
            // Raycasts alone can miss a collider containing the ray's origin.
            blocked = physics.OverlapSphere(origin, 0.0001f, inside, occluders, QueryTriggerInteraction.Collide) > 0 ||
                (distance > 0 && physics.Raycast(origin, offset / distance, distance, occluders,
                    QueryTriggerInteraction.Collide));
            inside[0] = null;
            return true;
        }

        bool Observable(Transform target) => target != null && target.gameObject.activeInHierarchy &&
            target.gameObject.scene == gameObject.scene && (!target.TryGetComponent<Renderer>(out var renderer) ||
            (renderer.enabled && !renderer.forceRenderingOff));

        // Compatible with GameCueCompanion.CanPerceive. Apply game permissions separately.
        public bool CanSee(Transform target) => Observable(target) &&
            Local(target.position, sightRange, out var v, out bool blocked) &&
            cone.CanSee(v.z, v.x, blocked, v.y);

        public Percept See(ObservedItem item, Transform target, bool allowed)
        {
            if (!allowed || !Observable(target) || !Local(target.position, sightRange, out var v, out bool blocked))
                return null;
            return cone.See(item, v.z, v.x, true, blocked, v.y);
        }

        public Percept Hear(Vector3 source, int strength = 100) =>
            Local(source, hearingRange, out var v, out bool blocked) ? cone.Hear(v.z, v.x, blocked, strength, v.y) : null;

        public Percept Nearby(Vector3 source, int strength = 100) =>
            Local(source, proximityRange, out var v, out bool blocked) ? cone.Nearby(v.z, v.x, strength, v.y, blocked) : null;

        // Supply matching current authorized descriptors and scene references. Bump generation on reuse.
        public PerceptionFrame Scan(Perception belief, string actor, long epoch, long revision, long tick, long sequence,
            ObservedItem[] permitted, Transform[] targets, Vector3[] soundPositions = null, Vector3[] proximityPositions = null)
        {
            if (belief == null) throw new ArgumentNullException(nameof(belief));
            if (!Ready() || permitted == null || targets == null || permitted.Length != targets.Length ||
                permitted.Length > 128 || (long)(soundPositions?.Length ?? 0) + (proximityPositions?.Length ?? 0) > 32)
                return belief.Sample(actor, epoch, revision, tick, sequence, null, null);

            var evidence = new List<Percept>();
            var live = new List<ObservedItem>();
            for (int i = 0; i < permitted.Length; ++i)
            {
                var sight = See(permitted[i], targets[i], true);
                if (sight == null) continue;
                evidence.Add(sight);
                if (sight.Item != null) live.Add(sight.Item);
            }
            foreach (var point in soundPositions ?? Array.Empty<Vector3>())
            {
                var cue = Hear(point);
                if (cue != null) evidence.Add(cue);
            }
            foreach (var point in proximityPositions ?? Array.Empty<Vector3>())
            {
                var cue = Nearby(point);
                if (cue != null) evidence.Add(cue);
            }
            return belief.Sample(actor, epoch, revision, tick, sequence, evidence.ToArray(), live.ToArray());
        }
    }
}
