using System;
using System.Threading;
using System.Threading.Tasks;
using LLMUnity;
using UnityEngine;

namespace LSM.GameAI.Samples
{
    // Optional adapter for LLMUnity 3.0.3. Give this component a dedicated local LLMAgent.
    public sealed class LLMUnityModel : MonoBehaviour, IGameModel
    {
        [SerializeField] private LLMAgent agent = null;
        private object _active;

        public async Task<string> GenerateAsync(ModelPrompt prompt, CancellationToken token)
        {
            var main = SynchronizationContext.Current
                ?? throw new InvalidOperationException("Call the adapter on Unity's main thread.");
            if (agent == null || agent.remote || agent.llm == null ||
                !string.IsNullOrEmpty(agent.save) || agent.debugPrompt)
                throw new InvalidOperationException("Use a dedicated local agent with saving and prompt logs off.");
            if (_active != null) throw new InvalidOperationException("Agent already in use.");

            token.ThrowIfCancellationRequested();
            object ticket = _active = new object();
            try
            {
                agent.systemPrompt = prompt.System;
                agent.numPredict = prompt.MaxTokens;
                agent.temperature = prompt.Temperature;
                await agent.ClearHistory();
                token.ThrowIfCancellationRequested();
                using (token.Register(() => main.Post(_ =>
                {
                    if (this != null && _active == ticket && agent != null) agent.CancelRequests();
                }, null)))
                {
                    return await agent.Chat(prompt.User, addToHistory: false);
                }
            }
            finally { _active = null; }
        }
    }
}
