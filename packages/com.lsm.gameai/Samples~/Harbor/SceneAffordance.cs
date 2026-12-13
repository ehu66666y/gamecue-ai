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
            if (!permitted || !eyes || !isActiveAndEnabled || !(radius >= 0 && radius < float.PositiveInfinity))
                return null;
            Vector3 offset = transform.position - eyes.position;
            if (offset.magnitude > radius || Physics.Linecast(eyes.position, transform.position, occluders,
                    QueryTriggerInteraction.Ignore)) return null;
            return new ObservedItem(objectId, Generation, description, verbs, tags, names,
                offset.magnitude, Vector3.Dot(eyes.forward, offset.normalized));
        }

        public bool Matches(Interaction command)
        {
            return isActiveAndEnabled && command?.Target != null && command.Target.Id == objectId &&
                Generation == command.Target.Generation && verbs != null && System.Array.IndexOf(verbs, command.Verb) >= 0;
        }
    }
}
