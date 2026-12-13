using System.Globalization;
using LSM.GameAI;
using LSM.GameAI.Local;

internal sealed class CommandLine
{
    public int Port { get; private set; } = 19771;
    public int UpstreamPort { get; private set; } = 8080;
    public int EmbedPort { get; private set; } = 8081;
    public int? MediaPort { get; private set; }
    public int MediaTimeoutMs { get; private set; } = 30000;
    public string? EmbedModel { get; private set; }
    public int Rounds { get; private set; } = 3;
    public string? Model { get; private set; }
    public DeploymentTier Tier { get; private set; } = DeploymentTier.Auto;
    public static DeploymentTier ParseTier(string tier) => tier switch
    {
        "auto" => DeploymentTier.Auto,
        "offline" => DeploymentTier.Offline,
        "intent" => DeploymentTier.Intent,
        "generate" => DeploymentTier.Generate,
        _ => throw new ArgumentException("Expected tier auto, offline, intent or generate.")
    };
    public string ProfileName { get; private set; } = "pocket";
    public GameProfile Profile => ProfileName switch
    {
        "pocket" => GameProfile.Pocket,
        "standard" => GameProfile.Standard,
        "authoring" => GameProfile.Authoring,
        _ => throw new ArgumentException("Unknown profile.")
    };

    public LocalChatModel? OpenModel() => Model == null ? null : new LocalChatModel(Model, UpstreamPort);
    public LocalEmbedder? OpenEmbedder() => EmbedModel == null ? null : new LocalEmbedder(EmbedModel, EmbedPort);
    public LocalMediaGenerator? OpenMedia() => MediaPort.HasValue ? new LocalMediaGenerator(MediaPort.Value) : null;

    public static CommandLine Parse(string[] args, bool bridge = false, bool bake = false, bool bench = false, bool media = false)
    {
        var result = new CommandLine { ProfileName = bake ? "authoring" : "pocket" };
        var seen = new HashSet<string>();
        for (int i = 0; i < args.Length; i += 2)
        {
            if (i + 1 == args.Length || !seen.Add(args[i]) || args[i + 1].StartsWith("--"))
                throw new ArgumentException("Missing argument or repeated option.");
            var value = args[i + 1];
            switch (args[i])
            {
                case "--port" when bridge: result.Port = ParsePort(value); break;
                case "--media-port" when bridge || media: result.MediaPort = ParsePort(value); break;
                case "--media-timeout-ms" when bridge || media:
                    if (!int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out int timeout)
                        || timeout is < 1 or > 120000)
                        throw new ArgumentException("--media-timeout-ms requires 1..120000.");
                    result.MediaTimeoutMs = timeout;
                    break;
                case "--upstream-port": result.UpstreamPort = ParsePort(value); break;
                case "--model": result.Model = value; break;
                case "--embed-model" when !bake: result.EmbedModel = value; break;
                case "--embed-port" when !bake: result.EmbedPort = ParsePort(value); break;
                case "--profile": result.ProfileName = value; break;
                case "--tier" when !bake: result.Tier = ParseTier(value); break;
                case "--rounds" when bench:
                    if (!int.TryParse(value, NumberStyles.None, CultureInfo.InvariantCulture, out var rounds)
                        || rounds is < 1 or > 50)
                        throw new ArgumentException("--rounds requires a number in 1..50.");
                    result.Rounds = rounds;
                    break;
                default: throw new ArgumentException("Unknown option.");
            }
        }

        switch (result.Tier)
        {
            case DeploymentTier.Offline:
                result.Model = null;
                result.EmbedModel = null;
                break;
            case DeploymentTier.Intent:
                result.Model = null;
                result.EmbedModel ??= "game-intent";
                break;
            case DeploymentTier.Generate:
                result.Model ??= "game-chat";
                result.EmbedModel ??= "game-intent";
                break;
        }
        if (result.Model == null && ((result.Tier == DeploymentTier.Auto && seen.Contains("--upstream-port")) || bake))
            throw new ArgumentException("Provide --model with bake or --upstream-port.");
        if (result.EmbedModel == null && result.Tier != DeploymentTier.Offline && seen.Contains("--embed-port"))
            throw new ArgumentException("Provide --embed-model with --embed-port.");
        if (bench && result.Model == null && result.EmbedModel == null)
            throw new ArgumentException("Provide --model or --embed-model with bench.");
        if (result.Tier is DeploymentTier.Offline or DeploymentTier.Intent) result.MediaPort = null;
        if (bridge && ((result.Model != null && result.Port == result.UpstreamPort)
            || (result.EmbedModel != null && result.Port == result.EmbedPort) || result.Port == result.MediaPort))
            throw new ArgumentException("Bridge and upstream ports must differ.");
        _ = result.Profile;
        return result;
    }

    private static int ParsePort(string text)
    {
        if (!int.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out var port)
            || port is < 1 or > 65535)
            throw new ArgumentException("Expected a port in 1..65535.");
        return port;
    }
}
