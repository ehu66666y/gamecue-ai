using System;
using LSM.GameAI.Cooperation;
using UnityEngine;

namespace GameCueSamples
{
    /// <summary>Scene-local loader. Read Model on the main thread before opening the input gate.</summary>
    [DisallowMultipleComponent]
    [AddComponentMenu("GameCue/Reader Startup")]
    public sealed class GameCueStartup : MonoBehaviour
    {
        [Tooltip("Optional. Defaults to Resources/GameCueLab.bytes.")]
        [SerializeField] TextAsset model = null;
        [Tooltip("Perform the entire load on the main thread. Always used in WebGL players.")]
        [SerializeField] bool blocking = false;

        readonly ReaderStartup loader = new ReaderStartup();
        public SpeechHead Model { get; private set; }
        public Exception Error { get; private set; }
        public bool Loading => loader.HasRequest;

        void OnEnable() => Reload();
        void OnDisable() => Cancel();
        void OnDestroy() => Cancel();

        public void Cancel()
        {
            loader.Cancel();
            Model = null;
            Error = null;
        }

        public void Reload()
        {
            Cancel();
            if (!isActiveAndEnabled) return;
            try
            {
                var asset = model != null ? model : Resources.Load<TextAsset>("GameCueLab");
                if (asset == null) throw new InvalidOperationException("Missing GameCueLab.bytes.");
                bool synchronous = blocking;
#if UNITY_WEBGL && !UNITY_EDITOR
                synchronous = true;
#endif
                // Access the TextAsset here. Only the managed byte array reaches the worker.
                loader.Begin(asset.bytes, synchronous);
            }
            catch (Exception error)
            {
                Fail(error);
                return;
            }
            Receive();
        }

        void Update() => Receive();

        void Receive()
        {
            if (!loader.TryTake(out var ready, out var error)) return;
            if (error != null) Fail(error);
            else
            {
                Model = ready;
                Debug.Log("GameCue reader ready.", this);
            }
        }

        void Fail(Exception error)
        {
            Error = error;
            Debug.LogException(error, this);
        }
    }
}
