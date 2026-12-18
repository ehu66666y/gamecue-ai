using System;
using System.Threading;

namespace LSM.GameAI.Cooperation
{
    /// <summary>One loading-screen request at a time. Call every public member on the game thread.</summary>
    public sealed class ReaderStartup
    {
        // The worker can only write its own request. It has no reference to the owner or the scene.
        sealed class Request
        {
            public volatile bool Stopped;
            public volatile bool Complete;
            public SpeechHead Model;
            public Exception Error;

            public void Run(object data)
            {
                try
                {
                    if (Stopped) return;
                    var head = new SpeechHead((byte[])data);
                    if (Stopped) return;
                    var rehearsal = new ReaderPrelude(head);
                    while (!Stopped && rehearsal.Step()) { }
                    if (!Stopped) Model = head;
                }
                catch (Exception error) { Error = error; }
                finally { Complete = true; } // Publish both fields before the game thread can take them.
            }
        }

        Request current;

        /// <summary>True until the current result is taken or cancelled, including a finished result.</summary>
        public bool HasRequest => current != null;

        /// <summary>Replace any request. Hand off a private byte array and never mutate it again.
        /// Set blocking only during a blocking load on a host without worker threads.</summary>
        public void Begin(byte[] ownedBytes, bool blocking = false)
        {
            Cancel();
            if (ownedBytes == null) throw new ArgumentNullException(nameof(ownedBytes));
            var next = current = new Request();
            if (blocking)
            {
                next.Run(ownedBytes);
                return;
            }
            try
            {
                if (!ThreadPool.QueueUserWorkItem(next.Run, ownedBytes))
                    throw new InvalidOperationException("Could not queue GameCue startup.");
            }
            catch (Exception error)
            {
                next.Error = error;
                next.Complete = true;
            }
        }

        /// <summary>Never waits. True consumes one result, either a model or an error.</summary>
        public bool TryTake(out SpeechHead model, out Exception error)
        {
            var request = current;
            model = null;
            error = null;
            if (request == null || !request.Complete) return false;
            current = null;
            model = request.Model;
            error = request.Error;
            return true;
        }

        /// <summary>Detach immediately, even if finished. Running work stops between lines.</summary>
        public void Cancel()
        {
            var old = current;
            current = null;
            if (old != null) old.Stopped = true;
        }
    }
}
