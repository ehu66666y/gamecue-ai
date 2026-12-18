using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI.Cooperation
{
    /// <summary>Optional loading-screen work. Shares only the initialized model.</summary>
    public sealed class ReaderPrelude
    {
        // Exercise the public reader and a short dialogue without inspecting the host's world.
        static readonly string[] Singles = {
            "Fold the linen.", "小弦，把缎子别好。", "Fold the cloth.", "叠一下帆布。",
            "Pin the leftmost one.", "叠一下离我最近的那块。", "Is the linen folded?",
            "取消。", "Pin the satin. No, pin the linen.", "叠一下缎子，改成叠麻布。"
        };
        static readonly string[] Replies = {
            "The satin, please.", "Actually, fold the linen.", "把它别好。", "Wait, pin it instead.", "Stop."
        };

        readonly SpeechReader reader;
        readonly TurnContext frame;
        readonly DialoguePort dialogue;
        int next;

        public ReaderPrelude(SpeechHead model)
        {
            if (model == null) throw new ArgumentNullException(nameof(model));
            var verbs = new Dictionary<string, string[]> {
                { "fold", new[] { "fold", "叠", "叠一下" } },
                { "pin", new[] { "pin", "别好" } }
            };
            reader = new SpeechReader(model, new InteractionSession(1), verbs, new[] { "Pip", "小弦" });
            reader.SetGlossary(new SpeechGlossary(new[] {
                "linen", "satin", "cloth", "canvas", "麻布", "缎子", "布料", "帆布"
            }));
            var actions = new[] { "fold", "pin" };
            frame = new TurnContext("rehearsal", 1, new[] {
                new ObservedItem("a", 1, "linen", actions, Array.Empty<string>(), new[] { "麻布", "cloth", "布料" }, 1, 0.7f),
                new ObservedItem("b", 1, "satin", actions, Array.Empty<string>(), new[] { "缎子", "cloth", "布料" }, 3, 0.2f)
            }, new Dictionary<string, float> { { "a", 3 }, { "b", 1 } },
               new Dictionary<string, float> { { "a", -1 }, { "b", 1 } });
            dialogue = new DialoguePort(reader, frame.Actor, () => frame, _ => "denied", _ => false);
        }

        /// <summary>Reads one synthetic line. Returns false after the last line. Safe to discard between calls.</summary>
        public bool Step()
        {
            int i = next;
            if (i >= Singles.Length + Replies.Length) return false;
            if (i < Singles.Length)
            {
                reader.Ask(Singles[i], frame, i + 1);
                reader.Invalidate();
            }
            else
            {
                int j = i - Singles.Length;
                if (j == 0) dialogue.Offer("fold", i + 1);
                dialogue.Ask(Replies[j], i + 2);
                if (j == Replies.Length - 1) dialogue.Stop();
            }
            ++next;
            return true;
        }

        public static void Run(SpeechHead model, CancellationToken cancellation = default)
        {
            cancellation.ThrowIfCancellationRequested();
            var work = new ReaderPrelude(model);
            while (work.Step()) cancellation.ThrowIfCancellationRequested();
        }

        /// <summary>For threaded hosts. Await before accepting input. Cancellation is cooperative between lines.</summary>
        public static Task RunAsync(SpeechHead model, CancellationToken cancellation = default) =>
            Task.Run(() => Run(model, cancellation), cancellation);
    }
}
