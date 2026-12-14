using System;
using LSM.GameAI;
using LSM.GameAI.Unity;
using UnityEngine;

// Editor entry point: -executeMethod GameCueSceneUiSmoke.Run
// Use a temporary room and keep native model loading off.
public static class GameCueSceneUiSmoke
{
    static int checks;

    static void Check(bool condition, string why)
    {
        checks++;
        if (!condition) throw new Exception(why);
    }

    static ScopedTurn Preview(GameCueCompanion actor, string input, string id)
    {
        actor.Submit(input);
        var ticket = actor.Current;
        Check(ticket?.CanConfirm == true && ticket.TargetId == id && !ticket.Dispatched,
            $"Expected a manual {id} preview, received {ticket?.Route} / {ticket?.Reason}.");
        return ticket;
    }

#if GAMECUE_UI_HOST
    // Only this host can advance the frame clock without running the editor.
    static void CheckOfferDeadlines(GameCueCompanion actor)
    {
        foreach (TurnPolicy policy in Enum.GetValues(typeof(TurnPolicy)))
        {
            actor.Policy = policy;
            actor.Prepare();
            Time.frameCount += 300;
            var old = Preview(actor, "Bring the red umbrella", "red");
            var press = new ConfirmationPress();
            press.Begin(old);
            Time.frameCount += 300;
            var fresh = Preview(actor, "Bring the blue umbrella", "blue");
            Check(press.Release(fresh) == null && !old.CanConfirm && !actor.Confirm(old),
                $"{policy} reused consent after an expired offer.");
            Time.frameCount += 300;
            Check(!actor.Confirm(fresh) && actor.Current.Route == "stale",
                $"{policy} renewed a preview without new input.");

            actor.Prepare();
            Time.frameCount += 299;
            var late = Preview(actor, "Bring the blue umbrella", "blue");
            Time.frameCount += 299;
            Check(actor.Confirm(late), $"{policy} charged reading time to a new preview.");
            Time.frameCount++;
            int applied = 0;
            Check(!actor.Complete(late, _ => ++applied == 1) && applied == 0,
                $"{policy} extended the deadline of a running action.");

            if (policy == TurnPolicy.Standard || policy == TurnPolicy.Scoped)
            {
                Preview(actor, "Walk to the door", "door");
                actor.Submit("How are you?");
                Time.frameCount += 299;
                var door = Preview(actor, "door", "door");
                Time.frameCount++;
                Check(actor.Confirm(door), $"{policy} lost the door offer after a side question.");
                actor.Stop();
            }

            var moved = Preview(actor, "Bring the red umbrella", "red");
            var position = actor.red.position;
            actor.red.position = new Vector3(-4, 0, 0);
            actor.CaptureContext();
            Check(!actor.Confirm(moved) && !moved.CanConfirm, $"{policy} confirmed a moved target.");
            actor.red.position = position;
            var disabled = Preview(actor, "Bring the blue umbrella", "blue");
            actor.gameObject.SetActive(false);
            actor.Submit("Bring the red umbrella");
            Check(!actor.Confirm(disabled) && actor.LastInput == "Bring the blue umbrella",
                $"{policy} accepted input while disabled.");
            actor.gameObject.SetActive(true);
            actor.Stop();
        }
    }
#endif

    public static void Run()
    {
        checks = 0;
        var room = new GameObject("GameCue Scene UI test");
        try
        {
            room.SetActive(false);
            var actor = room.AddComponent<GameCueCompanion>();
            actor.autoLoadModels = false;
            Transform Marker(string id, float x)
            {
                var marker = new GameObject(id).transform;
                marker.SetParent(room.transform, false);
                marker.position = new Vector3(x, 0, 0);
                return marker;
            }
            actor.player = Marker("player", -5);
            actor.red = Marker("red", -3);
            actor.blue = Marker("blue", 2);
            actor.door = Marker("door", 5);
            room.SetActive(true);
            var red = actor.red.position;
            var blue = actor.blue.position;
            Check(actor.Policy == TurnPolicy.Standard && !actor.sceneTurns, "Scene must be opt-in.");
            actor.experimental = true;
            Check(actor.Policy == TurnPolicy.Scoped, "A saved Scoped room changed policy.");
            actor.grounded = true;
            Check(actor.Policy == TurnPolicy.Grounded, "A saved Grounded room changed policy.");
            actor.sceneTurns = true;
            Check(actor.Policy == TurnPolicy.Scene, "Inspector Scene selection did not take priority.");
            actor.Policy = TurnPolicy.Standard;
            actor.Prepare();
            var old = Preview(actor, "Red", "red");
            var press = new ConfirmationPress();
            press.Begin(old);
            actor.Policy = TurnPolicy.Scene;
            actor.Policy = TurnPolicy.Standard;
            Check(!old.CanConfirm && !actor.Confirm(old), "Two switches before Update restored stale consent.");
            actor.Policy = TurnPolicy.Scene;
            Check(actor.sceneTurns && !actor.experimental && !actor.grounded, "Toolbar selection was not exclusive.");
            var scene = Preview(actor, "Bring the blue umbrella", "blue");
            Check(press.Release(scene) == null && !actor.Confirm(old) && scene.CanConfirm,
                "Press carried across a policy switch.");
            actor.Submit("");
            Check(!scene.CanConfirm && !actor.Confirm(scene), "Clearing the input left a valid Scene preview.");
#if GAMECUE_UI_HOST
            CheckOfferDeadlines(actor);
            actor.Policy = TurnPolicy.Scene;
            old = Preview(actor, "Bring the red umbrella", "red");
            Time.frameCount += 301;
            Check(!actor.Confirm(old) && actor.Current.Route == "stale", "Expired consent reached the host.");
            old = Preview(actor, "Bring the red umbrella", "red");
            Time.frameCount += 301;
            scene = Preview(actor, "Bring the blue umbrella", "blue");
            Check(!old.CanConfirm && scene != old, "An expired offer swallowed the next request.");
#endif
            old = Preview(actor, "Bring the red umbrella", "red");
            press.Begin(old);
            scene = Preview(actor, "Bring the blue umbrella", "blue");
            Check(press.Release(scene) == null && !actor.Confirm(old), "Correction reused the previous press.");
            Check(actor.Confirm(scene) && !actor.Confirm(scene), "Only a fresh single confirmation may start the action.");
            actor.Submit("停下");
            int applied = 0;
            Check(actor.Current.Route == "cancel" && !actor.Complete(scene, _ => ++applied == 1),
                "A cancelled Scene action could still finish.");
            actor.chinese = true;
            scene = Preview(actor, "把红伞递给我", "red");
            actor.Policy = TurnPolicy.Grounded;
            Check(!actor.sceneTurns && !scene.CanConfirm && !actor.Confirm(scene), "Leaving Scene retained a ticket.");
            actor.Policy = TurnPolicy.Scene;
            scene = Preview(actor, "把红伞递给我", "red");
            Check(actor.Confirm(scene) && actor.Complete(scene, _ => ++applied == 1) && applied == 1,
                "Fresh Scene consent did not reach the host exactly once.");
            Check(actor.red.position.Equals(red) && actor.blue.position.Equals(blue), "The planner moved a marker.");
            actor.Stop();
        }
        finally
        {
            UnityEngine.Object.DestroyImmediate(room);
        }
        Debug.Log("GAMECUE_SCENE_UI checks=" + checks);
    }
}
