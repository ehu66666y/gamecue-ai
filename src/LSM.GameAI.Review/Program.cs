using LSM.GameAI.Review;
using Microsoft.Extensions.Hosting;

if (args is ["--help"] or ["-h"])
{
    Console.WriteLine("GameCue review | Set GAMECUE_REVIEW_TOKEN in a trusted server process. " +
        "Disabled by default. See docs/REVIEW.md or docs/REVIEW.zh-CN.md.");
    return 0;
}
if (args.Length != 0)
{
    Console.Error.WriteLine("Use environment configuration only. See docs/REVIEW.md.");
    return 2;
}

try
{
    var settings = ReviewSettings.Read(Environment.GetEnvironmentVariable);
    using IReviewModel? model = settings.Provider switch
    {
        ReviewProvider.Disabled => null,
        ReviewProvider.Gguf => new LocalGguf(),
        _ => new ChatReviewModel(settings)
    };
    await using var app = ReviewServer.Create(settings, model);
    await app.StartAsync();
    Console.WriteLine($"GameCue review | 127.0.0.1:{settings.Port} | {settings.Provider} | bearer required");
    await app.WaitForShutdownAsync();
    return 0;
}
catch (InvalidSettingException error)
{
    Console.Error.WriteLine(error.Message);
    return 2;
}
catch (Exception error) when (error is not OutOfMemoryException)
{
    Console.Error.WriteLine("Review host failed. Check the provider configuration and local port.");
    return 2;
}
