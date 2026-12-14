using System;
using LSM.GameAI.Unity;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace LSM.GameAI.Editor
{
    public static class GameCuePerceptionMenu
    {
        const string Path = "Tools/GameCue AI/Create perception playground";

        [MenuItem(Path, true)]
        internal static bool Available() => !EditorApplication.isPlayingOrWillChangePlaymode &&
            !EditorApplication.isCompiling && PrefabStageUtility.GetCurrentPrefabStage() == null;

        [MenuItem(Path)]
        public static void Open() => OpenShelter();

        internal static void OpenShelter(bool? chinese = null)
        {
            if (!Available()) return;
            var existing = UnityEngine.Object.FindObjectOfType<GameCuePerceptionPlayground>();
            if (existing != null) Selection.activeGameObject = existing.gameObject;
            else CreateShelter(chinese);
        }

        // Keep all loaded scenes, including unsaved work. No scene or asset is written to disk.
        public static GameCuePerceptionPlayground Create() => CreateShelter(null);

        static GameCuePerceptionPlayground CreateShelter(bool? chinese)
        {
            if (!Available()) throw new InvalidOperationException("Create the playground in Edit mode outside a prefab.");
            var prior = SceneManager.GetActiveScene();
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            if (!scene.IsValid() || !scene.isLoaded) throw new InvalidOperationException("Could not open a new scene.");
            try
            {
                if (!SceneManager.SetActiveScene(scene)) throw new InvalidOperationException("Could not activate the playground scene.");
                var root = new GameObject("GameCue · Rain Shelter");
                var playground = root.AddComponent<GameCuePerceptionPlayground>();
                playground.chinese = chinese ?? (Application.systemLanguage == SystemLanguage.ChineseSimplified ||
                    Application.systemLanguage == SystemLanguage.ChineseTraditional);
                playground.paint = GameCuePerceptionPlayground.RecommendedShader();
                Undo.RegisterCreatedObjectUndo(root, "Create Rain Shelter");
                EditorSceneManager.MarkSceneDirty(scene);
                if (prior.IsValid() && prior.isLoaded) SceneManager.SetActiveScene(prior);
                Selection.activeGameObject = root;
                return playground;
            }
            catch
            {
                if (prior.IsValid() && prior.isLoaded) SceneManager.SetActiveScene(prior);
                EditorSceneManager.CloseScene(scene, true);
                throw;
            }
        }
    }
}
