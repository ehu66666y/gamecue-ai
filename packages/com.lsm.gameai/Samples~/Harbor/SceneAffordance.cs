using UnityEngine;

namespace LSM.GameAI.Samples
{
    // Give each active instance its own objectId. Attach to its interaction point.
    public sealed class SceneAffordance : MonoBehaviour
    {
        public string objectId, description;
        public string[] verbs, tags, names;
        public LayerMask occluders;
        private static long sequence;
        public long Generation { get; private set; }

        private void OnEnable() => Generation = ++sequence;

        public ObservedItem Observe(Transform eyes, float radius, bool permitted)
        {
            if (!permitted || !eyes || !isActiveAndEnabled) return null;
            var origin = eyes.position;
            var target = transform.position;
            if (!TryMeasure(target - origin, eyes.forward, radius, out var distance, out var alignment) ||
                Physics.Linecast(origin, target, occluders, QueryTriggerInteraction.Ignore))
                return null;
            return new ObservedItem(objectId, Generation, description, verbs, tags, names, distance, alignment);
        }

        internal static bool TryMeasure(Vector3 offset, Vector3 forward, float radius,
            out float distance, out float alignment)
        {
            distance = offset.magnitude;
            alignment = 0;
            if (!(radius >= 0 && radius < float.PositiveInfinity && distance <= radius)) return false;
            float dot = Vector3.Dot(forward, offset.normalized);
            if (float.IsNaN(dot) || float.IsInfinity(dot)) return false;
            // Parallel unit vectors can round just outside the cosine range.
            alignment = Mathf.Clamp(dot, -1f, 1f);
            return true;
        }

        public bool Matches(Interaction command)
        {
            return isActiveAndEnabled && command?.Target != null && command.Target.Id == objectId &&
                Generation == command.Target.Generation && verbs != null && System.Array.IndexOf(verbs, command.Verb) >= 0;
        }
    }
}
