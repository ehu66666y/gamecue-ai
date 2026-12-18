using System;
using LSM.GameAI;
using UnityEditor;
using UnityEngine;
using Frame = LSM.GameAI.GestureDirection.Frame;
using Ticket = LSM.GameAI.StoryAdvisor.Ticket;

namespace GameCueSamples
{
    // Inspector-only provider. The worker thread has no reference to a Unity object.
    internal sealed class FerryRehearsal
    {
        public volatile bool Veto;

        public string Decide(string instructions, string prompt, int count, int budgetMs, Func<bool> stop)
        {
            if (stop() || count != 1) return "";
            return Veto ? "{\"choice\":0}" : "{\"choice\":1}";
        }
    }

    [CustomEditor(typeof(GameCueFerry))]
    public sealed class GameCueFerryEditor : Editor
    {
        readonly FerryRehearsal _advice = new FerryRehearsal();
        StoryWorker _worker;
        Ticket _line;
        Frame _frame;
        int _revision;
        bool _preview;
        long _checkpoint;
        string _snapshot, _note = "";

        public override bool RequiresConstantRepaint() => _worker != null;

        void OnDisable() => Close();

        void Close()
        {
            if (target is GameCueFerry actor && actor) actor.EndLine(_line);
            _line = null;
            _worker?.Dispose();
            _worker = null;
        }

        void Begin(GameCueFerry actor, string beat, string tone, FerryDelivery delivery)
        {
            _frame = new Frame(actor.Speaker, "ferry_deck", "crossing", beat, tone, ++_revision,
                true, !_preview);
            _line = actor.Begin(_worker, _frame, delivery);
            _note = actor.StartError != "" ? actor.StartError :
                _line == null ? "Skipped. Check the status and cooldown." : "";
        }

        void Change(GameCueFerry actor, bool revise)
        {
            _frame = new Frame(_frame.Speaker, _frame.Scene, _frame.Plot, _frame.Beat, _frame.Tone,
                revise ? ++_revision : _revision, true, true);
            actor.UpdateLine(_line, _frame);
        }

        public override void OnInspectorGUI()
        {
            using (new EditorGUI.DisabledScope(Application.isPlaying)) DrawDefaultInspector();
            var actor = (GameCueFerry)target;
            if (!Application.isPlaying || !actor.isActiveAndEnabled)
            {
                if (_worker != null) Close();
                EditorGUILayout.HelpBox("Use Play Mode on a separate rehearsal character.", MessageType.Info);
                return;
            }
            EditorGUILayout.Space();
            EditorGUILayout.LabelField("Ferry rehearsal", EditorStyles.boldLabel);
            EditorGUILayout.LabelField("State", actor.Status + "   " + actor.Gesture);
            EditorGUI.ProgressBar(EditorGUILayout.GetControlRect(), actor.Weight, "Weight " + actor.Weight.ToString("P1"));
            var played = actor.Played;
            EditorGUILayout.LabelField("Receipts", played.Length == 0 ? "0" :
                played.Length + "   Last: " + played[played.Length - 1]);
            if (_worker == null)
            {
                using (new EditorGUI.DisabledScope(!actor.Ready || actor.Line != null))
                    if (GUILayout.Button("Start offline rehearsal"))
                    {
                        _worker = new StoryWorker();
                        if (!_worker.StartProvider(_advice.Decide)) Close();
                    }
                return;
            }
            if (GUILayout.Button("End rehearsal")) { Close(); return; }
            bool ours = _line != null && actor.Line == _line;
            if (actor.Line != null && !ours) return;
            if (!_worker.Ready && !ours)
                EditorGUILayout.LabelField("Provider", _worker.Error == "" ? "Starting…" : _worker.Error);
            using (new EditorGUI.DisabledScope(!actor.Ready || !_worker.Ready || ours))
            {
                _advice.Veto = EditorGUILayout.Toggle("Veto proposal", _advice.Veto);
                _preview = EditorGUILayout.Toggle("Prepare before speech", _preview);
                if (GUILayout.Button("Thank the ferryman"))
                    Begin(actor, "thanks_the_cloud_ferryman", "grateful",
                        new FerryDelivery(.52f, .46f, .12f, .78f, .55f));
                if (GUILayout.Button("Explain the mooring rule"))
                    Begin(actor, "explains_the_mooring_rule", "clear",
                        new FerryDelivery(.9f, .41f, .14f, .44f, .78f));
                if (GUILayout.Button("Listen for the bell"))
                    Begin(actor, "listens_for_the_tide_bell", "intent",
                        new FerryDelivery(.3f, .2f, .23f, .5f, .2f));
            }
            using (new EditorGUI.DisabledScope(!ours))
            {
                if (!_frame.Speaking && GUILayout.Button("Start speaking")) Change(actor, false);
                if (GUILayout.Button("Revise line (interrupt)")) Change(actor, true);
                if (GUILayout.Button("Stop")) actor.EndLine(_line);
                using (new EditorGUI.DisabledScope(actor.Status != "playing" || !actor.RehearsalDrawn))
                    if (GUILayout.Button("I see this motion in the Game view"))
                        _note = actor.ConfirmVisible(_line, Time.frameCount, actor.GameView)
                            ? "Visible receipt recorded." : "No matching contribution on this frame.";
            }
            EditorGUILayout.Space();
            if (GUILayout.Button("Capture in memory"))
            {
                string text = actor.Capture(_checkpoint + 1);
                if (text.Length == 0) _note = "Capture failed. Previous snapshot kept.";
                else
                {
                    _snapshot = text;
                    _note = "Captured checkpoint " + ++_checkpoint;
                }
            }
            using (new EditorGUI.DisabledScope(_snapshot == null))
                if (GUILayout.Button("Restore checkpoint " + _checkpoint))
                    _note = actor.Restore(_snapshot, _checkpoint) ? "Restored." : "Restore rejected.";
            if (_note != "") EditorGUILayout.HelpBox(_note, MessageType.Info);
        }
    }
}
