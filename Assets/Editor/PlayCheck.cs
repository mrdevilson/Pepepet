using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Batch smoke test. Call with -batchmode -executeMethod PlayCheck.Run (without -quit).
[InitializeOnLoad]
static class PlayCheck
{
    const string Key="PirogSmokeTest";
    static PlayCheck()
    {
        if(Application.isBatchMode && SessionState.GetBool(Key,false))
            EditorApplication.update+=Step;
    }

    public static void Run()
    {
        EditorSceneManager.OpenScene(System.Array.IndexOf(System.Environment.GetCommandLineArgs(),"-pepe")>=0 ? "Assets/PepeCat.unity":"Assets/Studio.unity");
        SessionState.SetBool(Key,true);
        EditorApplication.EnterPlaymode();
    }

    static int move=-1;
    static float testAt=.25f;
    static void Step()
    {
        if(!EditorApplication.isPlaying || Time.time<testAt)return;
        var pet=Object.FindFirstObjectByType<Pirog>();
        var anim=pet.GetComponent<Animation>();
        var list=anim.GetClip("Run")!=null ? Pirog.AllMoves : Pirog.Moves;
        if(move>=0 && !anim.IsPlaying(list[move])){
            Debug.LogError("Missing playback for "+list[move]);
            EditorApplication.Exit(1);
            return;
        }
        if(++move==list.Length){
            Debug.Log("PIROG Play mode passed "+list.Length);
            SessionState.EraseBool(Key);
            EditorApplication.Exit(0);
            return;
        }
        pet.Play(move);
        testAt=Time.time+.25f;
    }
}
