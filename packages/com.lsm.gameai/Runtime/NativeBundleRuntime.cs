using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    /// <summary>
    /// Optional Windows x64 CPU adapter. Supply it to GameBundle.OpenAsync so
    /// model hashes are checked before loading. One owner per native module.
    /// Await CloseAsync on scene teardown. Dispose waits for in-flight work.
    /// </summary>
    public sealed class NativeBundleRuntime : IBundleRuntime, IDisposable
    {
        private const string Library = "GameCueUnity";
        private const int OpenIntent = 1, OpenChat = 2, Embed = 3, Chat = 4, Rank = 5;
        private static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
        private readonly SemaphoreSlim _gate = new SemaphoreSlim(1, 1);
        private readonly CancellationTokenSource _stop = new CancellationTokenSource();
        private readonly byte[] _buffer = new byte[65536];
        private Task _closing;
        private ulong _lease;
        private string _intentPath, _chatPath;
        private int _intentThreads, _chatThreads, _rankedReviews;
        private float[] _accept, _reject;

        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern int gc_abi();
        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern ulong gc_acquire();
        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern void gc_cancel(ulong lease);
        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern void gc_release(ulong lease);
        [DllImport(Library, CallingConvention = CallingConvention.Cdecl)]
        private static extern int gc_call(ulong lease, int op, [In] byte[] a, int n, [In] byte[] b,
            int m, int param, [Out] byte[] output, int capacity);

        public string Name => "llama.cpp";
        /// <summary>Completed A/B rankings, excluding reviews resolved by the encoder alone.</summary>
        public int RankedReviews => Volatile.Read(ref _rankedReviews);
        public static bool IsSupported => RuntimeInformation.IsOSPlatform(OSPlatform.Windows)
            && RuntimeInformation.ProcessArchitecture == Architecture.X64;

        public static bool IsAvailable
        {
            get
            {
                if (!IsSupported) return false;
                try { return gc_abi() == 1; }
                catch (DllNotFoundException) { return false; }
                catch (EntryPointNotFoundException) { return false; }
                catch (BadImageFormatException) { return false; }
            }
        }

        private sealed class Encoder : ITextEmbedder
        {
            private readonly NativeBundleRuntime _owner;
            internal Encoder(NativeBundleRuntime owner) { _owner = owner; }

            public Task<float[][]> EmbedAsync(string[] texts, CancellationToken cancellationToken)
            {
                if (texts == null) throw new ArgumentNullException(nameof(texts));
                var copy = (string[])texts.Clone();
                return _owner.Schedule(token =>
                {
                    var output = new float[copy.Length][];
                    for (int i = 0; i < copy.Length; i++)
                        output[i] = _owner.Vector(copy[i], token);
                    return output;
                }, cancellationToken);
            }
        }

        public Task<ITextEmbedder> LoadIntentAsync(string path, int threads, CancellationToken token)
            => Schedule<ITextEmbedder>(ct =>
            {
                Open(OpenIntent, path, threads, ct, ref _intentPath, ref _intentThreads);
                return new Encoder(this);
            }, token);

        public Task<IGameModel> LoadGeneratorAsync(string path, int threads, CancellationToken token)
            => Schedule<IGameModel>(ct =>
            {
                Open(OpenChat, path, threads, ct, ref _chatPath, ref _chatThreads);
                return new DelegateModel(GenerateAsync);
            }, token);

        private void Open(int op, string path, int threads, CancellationToken token,
            ref string loaded, ref int loadedThreads)
        {
            if (threads < 1 || threads > 8) throw new ArgumentOutOfRangeException(nameof(threads));
            string fullPath = Path.GetFullPath(path);
            if (loaded != null)
            {
                if (loaded == fullPath && loadedThreads == threads) return;
                throw new InvalidOperationException("Close the current runtime before switching models.");
            }
            if (_lease == 0)
            {
                if (!IsAvailable) throw new PlatformNotSupportedException("GameCueUnity ABI 1 is unavailable.");
                _lease = gc_acquire();
                if (_lease == 0) throw new InvalidOperationException("Another GameCue native runtime is active.");
            }
            Call(op, fullPath, "", threads, token);
            loaded = fullPath;
            loadedThreads = threads;
        }

        private Task<string> GenerateAsync(ModelPrompt prompt, CancellationToken token)
            => Schedule(ct =>
            {
                if (prompt == null) throw new ArgumentNullException(nameof(prompt));
                // The bundled backend always decodes greedily.
                int size = Call(Chat, prompt.System, prompt.User, Math.Min(512, prompt.MaxTokens), ct);
                return Utf8.GetString(_buffer, 0, size);
            }, token);

        private int Call(int op, string first, string second, int parameter, CancellationToken token)
        {
            token.ThrowIfCancellationRequested();
            var a = Utf8.GetBytes(first);
            var b = Utf8.GetBytes(second);
            int size = gc_call(_lease, op, a, a.Length, b, b.Length, parameter, _buffer, _buffer.Length);
            token.ThrowIfCancellationRequested();
            if (size < 0 || size > _buffer.Length)
                throw new InvalidOperationException("Native inference failed (operation " + op + ", status " + size + ").");
            return size;
        }

        private float[] Vector(string text, CancellationToken token)
        {
            int size = Call(Embed, text, "", 0, token);
            if (size < 4 || size > 8192 || size % 4 != 0)
                throw new InvalidDataException("Invalid native embedding.");
            var values = new float[size / 4];
            Buffer.BlockCopy(_buffer, 0, values, 0, size);
            return values;
        }

        private static double Cosine(float[] a, float[] b)
        {
            if (a.Length != b.Length) throw new InvalidDataException("Inconsistent embedding dimensions.");
            double xy = 0, xx = 0, yy = 0;
            for (int i = 0; i < a.Length; ++i)
            {
                xy += a[i] * b[i];
                xx += a[i] * a[i];
                yy += b[i] * b[i];
            }
            if (!(xx > 0 && yy > 0)) throw new InvalidDataException("Empty embedding.");
            return xy / Math.Sqrt(xx * yy);
        }

        /// <summary>
        /// Optional reachability review for ScopedTurns. The world chooses the
        /// candidate. The models can agree or abstain, never issue a command.
        /// </summary>
        public Task<string> ReviewAsync(TurnReview turn, CancellationToken token)
        {
            if (turn == null) throw new ArgumentNullException(nameof(turn));
            return Schedule(ct =>
            {
                if (_intentPath == null || string.IsNullOrWhiteSpace(turn.Input)) return "";
                bool allowed = false;
                foreach (var item in turn.Options)
                    if (item.Id == turn.SuggestedId) allowed = true;
                if (!allowed) return "";
                _accept ??= Vector("请拿你手边最容易够到的那件给我。Pass me the one easiest for you to reach.", ct);
                _reject ??= Vector("我想聊聊天，不需要你拿东西。No request, just a conversation.", ct);
                var query = Vector(turn.Input, ct);
                double positive = Cosine(query, _accept);
                double delta = positive - Cosine(query, _reject);
                if (delta >= .18 && positive >= .68) return turn.SuggestedId;
                if (delta <= -.10) return "";
                if (_chatPath == null) return delta >= .12 ? turn.SuggestedId : "";
                const string prompt = "你是同伴。A 表示玩家请你拿你最容易够到的那件。B 表示其他意思、问题、不拿或不确定。"
                    + "拿你手边那件 → A。你带伞了吗 → B。Answer A for an explicit request for the item "
                    + "easiest for YOU to reach. Otherwise answer B. Reply A or B only.";
                if (Call(Rank, prompt, turn.Input, 200, ct) != 8) return "";
                Interlocked.Increment(ref _rankedReviews);
                return BitConverter.ToSingle(_buffer, 0) - BitConverter.ToSingle(_buffer, 4) >= 1.5f
                    ? turn.SuggestedId : "";
            }, token);
        }

        // A queued cancellation never calls gc_cancel on another caller's work.
        private async Task<T> Schedule<T>(Func<CancellationToken, T> operation, CancellationToken token)
        {
            CancellationTokenSource linked;
            lock (_stop)
            {
                if (_closing != null) throw new ObjectDisposedException(nameof(NativeBundleRuntime));
                linked = CancellationTokenSource.CreateLinkedTokenSource(token, _stop.Token);
            }
            using (linked)
            {
                var ct = linked.Token;
                await _gate.WaitAsync(ct).ConfigureAwait(false);
                try
                {
                    return await Task.Run(() =>
                    {
                        using (ct.Register(() => { if (_lease != 0) gc_cancel(_lease); }))
                        {
                            ct.ThrowIfCancellationRequested();
                            T result = operation(ct);
                            ct.ThrowIfCancellationRequested();
                            return result;
                        }
                    }, ct).ConfigureAwait(false);
                }
                finally { _gate.Release(); }
            }
        }

        public Task CloseAsync()
        {
            lock (_stop)
            {
                if (_closing != null) return _closing;
                _stop.Cancel();
                return _closing = Task.Run(async () =>
                {
                    await _gate.WaitAsync().ConfigureAwait(false);
                    try
                    {
                        if (_lease != 0) gc_release(_lease);
                        _lease = 0;
                        Array.Clear(_buffer, 0, _buffer.Length);
                        GC.SuppressFinalize(this);
                    }
                    finally { _gate.Release(); }
                });
            }
        }

        ~NativeBundleRuntime()
        {
            if (_lease != 0) gc_release(_lease);
        }

        public void Dispose() => CloseAsync().GetAwaiter().GetResult();
    }
}
