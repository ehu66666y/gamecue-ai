using System;
using System.Linq;
using LSM.GameAI.Editor;
using LSM.GameAI.Unity;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

// Copy to Assets/Editor in a test project. Run with -executeMethod RainShelterEditorSmoke.Run.
// This checks real Unity physics and meshes in Edit mode. It does not simulate GUI clicks.
public static class RainShelterEditorSmoke
{
    static int checks;
    static void Check(bool ok, string message)
    {
        ++checks;
        if (!ok) throw new InvalidOperationException(message);
    }

    static MeshRenderer Canopy(GameCuePerceptionPlayground demo, string color) =>
        demo.GetComponentsInChildren<MeshRenderer>().Single(r => r.name == "Canopy" &&
            r.transform.parent.name.StartsWith(color, StringComparison.Ordinal));

    static void Block(GameCuePerceptionPlayground demo, Transform eye, Transform target, Action test)
    {
        // Independent of the playground's screen flag. Leave synchronization to the real sensor host.
        var obstacle = new GameObject("Temporary blocker") { layer = eye.gameObject.layer };
        try
        {
            obstacle.transform.SetParent(demo.transform, false);
            obstacle.transform.position = (eye.position + target.position) * .5f;
            obstacle.AddComponent<BoxCollider>().size = new Vector3(.55f, 1.5f, .4f);
            test();
        }
        finally { UnityEngine.Object.DestroyImmediate(obstacle); }
    }

    static void Verify(GameCuePerceptionPlayground demo)
    {
        Check(demo.transform.childCount == 0, "Generated content was saved into the editor scene.");
        demo.BeginRoom();
        var sensor = demo.GetComponentInChildren<GameCueSensor>();
        var camera = demo.GetComponentInChildren<Camera>();
        Check(sensor != null && camera != null && demo.transform.childCount == 1, "Missing generated stage.");
        Check(demo.GetComponentsInChildren<Collider>().Count(c => c.enabled) == 1, "Expected a single bamboo blocker.");
        var red = Canopy(demo, "red");
        var blue = Canopy(demo, "blue");
        Check(!sensor.CanSee(red.transform) && !sensor.CanSee(blue.transform) && demo.View.Items.Length == 0,
            "A closed screen exposed a target.");
        Check(demo.LastSound?.Kind == "sound" && demo.LastSound.Item == null && demo.LastSound.Direction == "unknown" &&
            demo.LastSound.Strength < LSM.GameAI.Percept.Localized, "A faint chime revealed identity or direction.");
        Check(!demo.Preview("red") && !demo.Confirm(null), "A hidden target was actionable.");
        demo.Command(KeyCode.W);
        Check(sensor.CanSee(red.transform) && sensor.CanSee(blue.transform) && demo.View.Items.Length == 2,
            "The actual raised blind did not clear the sensor rays.");
        Check(!demo.Preview("") && demo.Status == "choose", "A two-way choice was guessed.");
        demo.Command(KeyCode.L);
        Check(demo.View.ForSignal().Items.Length == 0 && demo.LastSound?.Direction == "left",
            "An audible chime was attributed to a visible object.");
        demo.Command(KeyCode.A);
        Check(demo.View.Items.Length == 0 && demo.View.Reason == "glimpse", "Distance did not limit recognition.");
        demo.Command(KeyCode.D);
        demo.Command(KeyCode.F);
        Check(demo.View.Items.Length == 0 && demo.View.Reason == "last_seen", "Turning away left an actionable target.");
        demo.Command(KeyCode.T);
        Check(demo.View.MemoryCount == 0, "Memory failed to expire.");
        demo.Command(KeyCode.F);
        Check(demo.Preview("红伞"), "A visible red umbrella could not be previewed.");
        var old = demo.Current;
        Block(demo, sensor.transform, red.transform, () =>
            Check(!demo.Confirm(old) && demo.Current == null, "A new collider was ignored during confirmation."));
        Check(demo.Preview("blue"), "Removing the blocker did not restore visibility.");
        old = demo.Current;
        blue.enabled = false;
        Check(!demo.Confirm(old), "An invisible renderer was actionable.");
        blue.enabled = true;
        demo.Command(KeyCode.Alpha1);
        old = demo.Current;
        demo.Command(KeyCode.X);
        Check(red == null && demo.View.Items.Single(i => i.Id == "red").Generation > old.Target.Generation &&
            !demo.Confirm(old), "Replacing an umbrella retained its generation or receipt.");
        red = Canopy(demo, "red");
        demo.Command(KeyCode.Alpha1);
        old = demo.Current;
        demo.Command(KeyCode.Alpha2);
        Check(!demo.Confirm(old) && demo.Current.Target.Id == "blue", "Old press acted on the replacement.");
        old = demo.Current;
        demo.Edit("");
        Check(!demo.Confirm(old) && demo.OpenCount == 0, "Erasing the input left stale consent.");
        Check(demo.Preview("blue") && demo.Confirm(demo.Current), "Fresh selection failed.");
        demo.Command(KeyCode.H);
        demo.AdvanceTicks(24);
        Check(demo.View.Items.Length == 0 && demo.View.MemoryCount == 0 && demo.OpenCount == 0,
            "Revoking permission failed to stop an action.");
        demo.Command(KeyCode.H);
        demo.Command(KeyCode.Alpha1);
        demo.Command(KeyCode.C);
        demo.AdvanceTicks(23);
        Check(demo.Current?.State == "running" && demo.OpenCount == 0, "Committed before the time limit.");
        Block(demo, sensor.transform, red.transform, () => demo.AdvanceTicks(1));
        Check(demo.OpenCount == 0 && demo.Current == null, "A new collider did not prevent settlement.");
        demo.Command(KeyCode.Alpha2);
        old = demo.Current;
        demo.Command(KeyCode.T);
        Check(demo.Status == "expired" && !demo.Confirm(old), "An expired receipt started an action.");
        demo.Command(KeyCode.Alpha2);
        demo.Command(KeyCode.C);
        demo.Command(KeyCode.T);
        Check(demo.Status == "expired" && demo.OpenCount == 0, "Skipping to expiry committed an action.");
        demo.Command(KeyCode.Alpha2);
        demo.Command(KeyCode.C);
        demo.AdvanceTicks(23);
        demo.Command(KeyCode.Escape);
        demo.AdvanceTicks(1);
        Check(demo.Current == null && demo.OpenCount == 0, "Escape failed to withdraw before opening.");
        var cloth = blue.GetComponent<MeshFilter>().sharedMesh;
        float foldedWidth = cloth.bounds.size.x;
        demo.Command(KeyCode.Alpha2);
        demo.Command(KeyCode.C);
        demo.AdvanceTicks(24);
        demo.AdvanceTicks(4);
        Check(demo.OpenCount == 1 && demo.Status == "opened" && cloth.bounds.size.x > foldedWidth * 3 &&
            demo.View.Items.Single().Id == "red", "The confirmed canopy did not open exactly once.");
        demo.Command(KeyCode.R);
        Check(demo.OpenCount == 0 && demo.View.Items.Length == 0 && demo.Current == null, "Reset retained an action.");
        demo.EndRoom();
        Check(demo.transform.childCount == 0 && camera == null && sensor == null && cloth == null,
            "Generated resources outlived the room.");
    }

    public static void Run()
    {
        checks = 0;
        var original = SceneManager.GetActiveScene();
        var previousSelection = Selection.objects;
        Scene guard = default, own = default;
        GameCuePerceptionPlayground demo = null;
        try
        {
            guard = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            Check(SceneManager.SetActiveScene(guard), "Could not set up the unsaved guard scene.");
            var unsaved = new GameObject("Unsaved edit");
            EditorSceneManager.MarkSceneDirty(guard);
            demo = GameCuePerceptionMenu.Create();
            own = demo.gameObject.scene;
            Check(own != guard && own != original && own.rootCount == 1 && string.IsNullOrEmpty(own.path),
                "The menu did not create a separate unsaved scene.");
            Check(SceneManager.GetActiveScene() == guard, "Creating a shelter changed the active editing scene.");
            int count = SceneManager.sceneCount;
            Selection.activeGameObject = unsaved;
            GameCuePerceptionMenu.Open();
            Check(SceneManager.sceneCount == count && Selection.activeGameObject == demo.gameObject &&
                SceneManager.GetActiveScene() == guard, "Reopening duplicated the shelter or lost the active scene.");
            Verify(demo);
            Check(guard.isLoaded && guard.isDirty && guard.rootCount == 1 && unsaved != null && unsaved.scene == guard,
                "The existing unsaved scene was modified or closed.");
        }
        finally
        {
            if (demo != null) demo.EndRoom();
            if (original.IsValid() && original.isLoaded) SceneManager.SetActiveScene(original);
            if (own.IsValid() && own.isLoaded && own != original && own != guard) EditorSceneManager.CloseScene(own, true);
            if (guard.IsValid() && guard.isLoaded && guard != original) EditorSceneManager.CloseScene(guard, true);
            Selection.objects = previousSelection;
        }
        Debug.Log("GAMECUE_RAIN_SHELTER_EDITOR checks=" + checks);
    }
}
