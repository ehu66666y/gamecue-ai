using System;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    [Serializable]
    public sealed class ControlCase
    {
        public string id;
        public string input;
        public string expected;
        public bool mustHalt;
    }

    // Test with a dedicated client. No motor, scene or live player history is needed.
    [Serializable]
    public sealed class ControlChecks
    {
        public string requestId;
        public string language;
        public ControlCase[] cases;

        public async Task<ControlReport> RunAsync(GameAIClient client, ControlRequest request,
            DeploymentTier tier, CancellationToken cancellationToken = default)
        {
            if (client == null || request == null) throw new ArgumentNullException();
            if (tier < DeploymentTier.Offline || tier > DeploymentTier.Generate)
                throw new ArgumentException("Select an explicit test tier.");
            request.Validate();
            if (requestId != request.id || language != request.language ||
                cases == null || cases.Length < 1 || cases.Length > 256)
                throw new ArgumentException("Expected 1 to 256 cases for this request and language.");
            var ids = new HashSet<string>(StringComparer.Ordinal);
            var plan = new List<(string Id, string Input, string Expected, bool Halt)>();
            foreach (var test in cases)
            {
                if (test == null) throw new ArgumentException("Missing case.");
                Rules.Identifier(test.id, 64, "case id");
                if (!ids.Add(test.id) || !Rules.PlainLine(test.input, 1024) ||
                    !Array.Exists(request.options, o => o.id == test.expected) ||
                    (test.mustHalt && test.expected != request.fallback))
                    throw new ArgumentException("Invalid control check " + test.id);
                plan.Add((test.id, test.input, test.expected, test.mustHalt));
            }

            var probe = request.Copy();
            var report = new ControlReport();
            var times = new List<long>();
            foreach (var test in plan)
            {
                probe.input = test.Input;
                var reply = await client.DecideAsync(probe, tier, cancellationToken);
                bool offline = tier == DeploymentTier.Offline;
                string expected = offline ? probe.fallback : test.Expected;
                bool valid = test.Halt ? reply.Reason == ReplyReason.Halted :
                    offline ? reply.Reason == ReplyReason.Offline :
                    reply.Reason == ReplyReason.Ok || reply.Reason == ReplyReason.LowConfidence;
                report.Total++;
                if (reply.Reason == ReplyReason.Halted) report.Halted++;
                if (reply.Reason == ReplyReason.Ok) times.Add(reply.ElapsedMs);
                if (valid && reply.ChoiceId == expected) continue;
                if (reply.Action != "stop" && reply.Action != "idle") report.WrongActions++;
                report.Failures.Add(new ControlFailure(test.Id, expected, reply));
            }
            times.Sort();
            report.ModelHits = times.Count;
            if (times.Count > 0) report.ModelP95Ms = times[(int)Math.Ceiling(0.95 * times.Count) - 1];
            return report;
        }
    }

    public sealed class ControlReport
    {
        public int Total { get; internal set; }
        public int Passed => Total - Failures.Count;
        public bool Ok => Failures.Count == 0;
        public int Halted { get; internal set; }
        public int WrongActions { get; internal set; }
        public int ModelHits { get; internal set; }
        public long? ModelP95Ms { get; internal set; }
        public List<ControlFailure> Failures { get; } = new List<ControlFailure>();
    }

    public sealed class ControlFailure
    {
        public string Id { get; }
        public string Expected { get; }
        public string Actual { get; }
        public ReplyReason Reason { get; }

        internal ControlFailure(string id, string expected, ControlReply reply)
        {
            Id = id;
            Expected = expected;
            Actual = reply.ChoiceId;
            Reason = reply.Reason;
        }
    }
}
