using System.Text.Json;
using LSM.GameAI;

internal static class SideDialogueTests
{
    static void Expect(bool value)
    {
        if (!value) throw new Exception("Dialogue boundary or reference failed.");
    }

    public static void Run()
    {
        var pack = JsonSerializer.Deserialize<DialogueCatalog>(File.ReadAllText("godot/data/side_dialogue.json"),
            new JsonSerializerOptions { IncludeFields = true })!;
        var a = new SideDialogue(pack);
        var b = new SideDialogue(pack,1);
        pack.facts[0].answers[0] = "edited";
        Expect(a.Turn("明天早上吃什么？","camp").Text.Contains("小米粥"));
        Expect(b.Turn("What’s for breakfast tomorrow?","camp").Fact == "breakfast");
        Expect(a.Turn("去","camp").Choice == "go" && b.Turn("No!","camp").Choice == "stay");
        Expect(a.Turn("去？","camp").Route == "clarify" && b.Turn("go","camp",false).Choice == "");
        Expect(a.Turn("去，明天早上吃什么？","camp").Route == "unrelated");
        Expect(b.Turn("Stop, what's for breakfast?","room").Route == "cancel");
        var t = a.Turn("明天早餐菜单","camp",mode:"rank");
        Expect(t.Source == "pending" && b.Complete(t,"breakfast") == null);
        Expect(a.Complete(t,"go").Source == "rejected" && a.Complete(t,"breakfast") == null);
        t = a.Turn("明早吃点啥","room",mode:"rank");
        Expect(a.Complete(t,"breakfast").Text.Contains("小米粥"));
        t = a.Turn("anyone here","room",mode:"text");
        Expect(a.Complete(t,"go").Choice == "");
        t = a.Turn("hi there","room",mode:"text");
        a.Turn("去","room");
        Expect(a.Complete(t,"late") == null && a.Events.Last().Source == "superseded");
        for (int i=0;i<40;i++) a.Turn("hi","camp");
        Expect(a.Events.Count == 32 && b.Events.Count == 1);
        ObservedItem Item(string id,float d) => new(id,5,id,["bring"],["umbrella"],distance:d);
        var left = Item("left",1);
        var right = Item("right",2);
        Expect(SideDialogue.Pick([right,left]) == left && SideDialogue.Pick([right,left],true) == right);
        Expect(SideDialogue.Pick([left,left]) == null && SideDialogue.Pick([left,Item("tie",1.001f)]) == null);
    }
}
