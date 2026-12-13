using System;
using System.Threading;
using UnityEngine;
using UnityEngine.Events;

namespace LSM.GameAI.Samples
{
    public sealed class HarborExample : MonoBehaviour
    {
        [SerializeField] private TextAsset harbor = null;
        [SerializeField] private MonoBehaviour localModel = null;
        [SerializeField] private UnityEvent<string> onLine = new UnityEvent<string>();
        [SerializeField] private UnityEvent<string> onDecision = new UnityEvent<string>();

        private GameAIClient _client;
        private CuePack _pack;
        private CancellationTokenSource _scene;
        private int _turn;

        private void Awake()
        {
            _pack = JsonUtility.FromJson<CuePack>(harbor.text);
            _pack.Validate();
            if (localModel != null && !(localModel is IGameModel))
                throw new InvalidOperationException("Assign a component implementing IGameModel.");
            _client = new GameAIClient(localModel as IGameModel, GameProfile.Pocket);
        }

        private void OnEnable() => _scene = new CancellationTokenSource();

        private void OnDisable()
        {
            _turn++;
            _scene.Cancel();
            _scene.Dispose();
        }

        public void AskFerryman(string question)
        {
            var cue = _pack.Get("harbor.last_ferry");
            cue.input = question;
            Play(cue);
        }

        public void AskPorter() => Play(_pack.Get("harbor.porter"));

        private async void Play(GameCue cue)
        {
            if (!isActiveAndEnabled) return;
            int turn = ++_turn;
            var token = _scene.Token;
            try
            {
                var reply = await _client.RunAsync(cue, token);
                if (token.IsCancellationRequested || turn != _turn) return;
                if (reply.ChoiceId == null) onLine.Invoke(reply.Text);
                else onDecision.Invoke(reply.ChoiceId);
            }
            catch (OperationCanceledException) when (token.IsCancellationRequested) { }
            catch (ArgumentException error) { Debug.LogWarning(error.Message, this); }
        }
    }
}
