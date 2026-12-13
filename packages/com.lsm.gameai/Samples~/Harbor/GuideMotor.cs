using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;

namespace LSM.GameAI.Samples
{
    // Bind to a dedicated NPC, on the main thread. The game supplies currently reachable markers.
    [RequireComponent(typeof(NavMeshAgent))]
    public sealed class GuideMotor : MonoBehaviour
    {
        [SerializeField] private string actorId = "lin";
        [SerializeField] private float maxSpeed = 4f;
        private int _revision;
        private NavMeshAgent _agent;
        private Transform _target;
        private bool _moving;
        private bool _follow;
        private float _nextPath;

        private void Awake() => _agent = GetComponent<NavMeshAgent>();
        private void OnDisable() => Stop();

        public void Stop()
        {
            _revision++;
            _moving = false;
            _target = null;
            if (_agent && _agent.isActiveAndEnabled && _agent.isOnNavMesh)
                _agent.isStopped = true;
        }

        // Call before awaiting DecideAsync. Manual input and scene transitions invalidate the ticket.
        public void Begin(ControlRequest request)
        {
            Stop();
            request.actorId = actorId;
            request.revision = _revision;
        }

        public bool TryApply(ControlReply reply, IReadOnlyDictionary<string, Transform> markers)
        {
            if (!isActiveAndEnabled || !reply.IsCurrent(actorId, _revision)) return false;
            Stop();
            if (reply.Action == "stop" || reply.Action == "idle") return true;
            // This motor deliberately leaves face and interact to the host.
            if (reply.Action != "walk" && reply.Action != "run" && reply.Action != "follow") return false;
            if (!markers.TryGetValue(reply.TargetId, out var target) || !target || !target.gameObject.activeInHierarchy ||
                !_agent.isActiveAndEnabled || !_agent.isOnNavMesh || maxSpeed <= 0) return false;
            _moving = true;
            _follow = reply.Action == "follow";
            _target = target;
            _agent.speed = maxSpeed * reply.Pace;
            return Repath();
        }

        private bool Repath()
        {
            _nextPath = Time.time + 0.25f;
            if (!_agent.SetDestination(_target.position))
            {
                Stop();
                return false;
            }
            _agent.isStopped = false;
            return true;
        }

        private void Update()
        {
            if (!_moving) return;
            if (!_target || !_target.gameObject.activeInHierarchy || !_agent.isActiveAndEnabled || !_agent.isOnNavMesh)
            {
                Stop();
                return;
            }
            if (_agent.pathPending) return;
            if (_agent.pathStatus != NavMeshPathStatus.PathComplete) Stop();
            else if (_follow)
            {
                if (Time.time >= _nextPath && (_target.position - _agent.destination).sqrMagnitude > 0.04f)
                    Repath();
            }
            else if (!_agent.hasPath || _agent.remainingDistance <= _agent.stoppingDistance) Stop();
        }
    }
}
