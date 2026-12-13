using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.Unicode;

namespace LSM.GameAI.Local;

public static class GameJson
{
    public static JsonSerializerOptions CreateOptions(bool pretty = false) => new()
    {
        IncludeFields = true,
        AllowDuplicateProperties = false,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        PropertyNameCaseInsensitive = false,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        MaxDepth = 12,
        WriteIndented = pretty,
        Encoder = JavaScriptEncoder.Create(UnicodeRanges.BasicLatin, UnicodeRanges.CjkUnifiedIdeographs,
            UnicodeRanges.CjkSymbolsandPunctuation, UnicodeRanges.HalfwidthandFullwidthForms,
            UnicodeRanges.GeneralPunctuation),
        Converters = { new JsonStringEnumConverter<ReplyReason>(JsonNamingPolicy.CamelCase, false) }
    };

    public static CuePack ReadPack(string path)
    {
        using var file = File.OpenRead(path);
        var pack = JsonSerializer.Deserialize<CuePack>(file, CreateOptions())
            ?? throw new ArgumentException("Expected a cue pack object.");
        pack.Validate();
        return pack;
    }

    public static void WriteNewPack(string path, CuePack pack)
    {
        pack.Validate();
        var bytes = JsonSerializer.SerializeToUtf8Bytes(pack, CreateOptions(true));
        string temp = Path.GetFullPath(path) + "." + Guid.NewGuid().ToString("N") + ".tmp";
        try
        {
            using (var stream = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                stream.Write(bytes);
            File.Move(temp, path, overwrite: false);
        }
        finally
        {
            File.Delete(temp);
        }
    }
}
