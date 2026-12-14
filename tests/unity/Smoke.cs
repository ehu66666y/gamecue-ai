using System;
using System.Threading.Tasks;
using LSM.GameAI;
using LSM.GameAI.Editor;
using LSM.GameAI.Samples;
using LSM.GameAI.Unity;
using UnityEditor;
using UnityEngine;

public static class GameAISmoke
{
    private static int CheckHarbor()
    {
        var json = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Harbor/harbor.json");
        if (json == null) throw new Exception("No harbor data.");
        var pack = JsonUtility.FromJson<CuePack>(json.text);
        pack.Validate();
        if (pack.cues.Length != 6 || !typeof(HarborExample).IsSubclassOf(typeof(MonoBehaviour)))
            throw new Exception("Sample did not import.");
        var offline = new GameAIClient();
        var line = pack.Get("harbor.last_ferry");
        var reply = offline.RunAsync(line).GetAwaiter().GetResult();
        if (reply.Reason != ReplyReason.Offline || reply.Text != "钱收回去。潮水都掉头了，去客栈睡一晚吧。")
            throw new Exception("Offline text mismatch.");
        var action = pack.Get("harbor.porter");
        if (offline.RunAsync(action).GetAwaiter().GetResult().ChoiceId != "cover")
            throw new Exception("Offline choice mismatch.");
        var fixture = new GameAIClient(new DelegateModel((prompt, token) => Task.FromResult("store")));
        if (fixture.RunAsync(action).GetAwaiter().GetResult().ChoiceId != "store")
            throw new Exception("In-process dispatch mismatch.");
        return pack.cues.Length;
    }

    private static void ExpectPreview(GameCueCompanion actor, string target)
    {
        var turn = actor.Current;
        if (turn == null || turn.Route != "preview" || turn.TargetId != target ||
            !turn.CanConfirm || turn.Dispatched)
            throw new Exception("Expected an unconfirmed preview for " + target + ".");
    }

    private static void CheckCompanion()
    {
        GameCueStudio.Open();
        var windows = Resources.FindObjectsOfTypeAll<GameCueStudio>();
        if (windows.Length == 0) throw new Exception("Studio did not open.");
        try
        {
            var actor = GameCueStudio.CreateDemo();
            if (actor == null || !actor.gameObject.activeInHierarchy || actor.player == null ||
                actor.red == null || actor.blue == null || actor.door == null || actor.stove == null ||
                actor.red == actor.blue || actor.transform == actor.player)
                throw new Exception("Companion demo references are missing or aliased.");

            actor.autoLoadModels = false;
            actor.experimental = true;
            actor.Prepare();
            var start = actor.transform.position;
            var red = actor.red.position;
            var blue = actor.blue.position;
            actor.Submit("Red");
            ExpectPreview(actor, "red");
            actor.Submit("Red, wait, switch to blue");
            ExpectPreview(actor, "blue");
            actor.Stop();
            if ((actor.Current != null && actor.Current.CanConfirm) || actor.Confirm())
                throw new Exception("A stopped preview was still confirmable.");
            if (actor.transform.position != start || actor.red.position != red || actor.blue.position != blue)
                throw new Exception("Preview, switch or cancellation moved a scene object.");

            actor.experimental = false;
            actor.Prepare();
            if (actor.Confirm()) throw new Exception("Reset retained a previous confirmation.");
            actor.Submit("Red");
            ExpectPreview(actor, "red");
            if (!actor.Confirm() || actor.Confirm())
                throw new Exception("A fresh preview must be confirmable exactly once.");
            actor.Stop();
        }
        finally
        {
            foreach (var window in windows)
                if (window != null) window.Close();
        }
    }

    public static void Run()
    {
        var cues = CheckHarbor();
        CheckCompanion();
        Debug.Log("LSM_GAMEAI_UNITY_PASS " + Application.unityVersion + " cues=" + cues + " companion=pass");
    }
}
