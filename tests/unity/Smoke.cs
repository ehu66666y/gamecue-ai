using System;
using System.Threading.Tasks;
using LSM.GameAI;
using LSM.GameAI.Samples;
using UnityEditor;
using UnityEngine;

public static class GameAISmoke
{
    public static void Run()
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
        Debug.Log("LSM_GAMEAI_UNITY_PASS " + Application.unityVersion + " cues=" + pack.cues.Length);
    }
}
