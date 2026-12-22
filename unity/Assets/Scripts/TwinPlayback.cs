using System.IO;
using UnityEngine;

/// Level-2 visualisation: moves a capsule along a modelled GI tract using the exported twin.json.
/// SETUP: create 4 pairs of empty GameObjects (start/end) along your tract mesh in the order
/// oesophagus, stomach, small intestine, colon; assign them below; assign the capsule.
public class TwinPlayback : MonoBehaviour
{
    public Transform capsule;
    public Transform[] segmentStart = new Transform[4];
    public Transform[] segmentEnd = new Transform[4];
    [Tooltip("Simulated hours that pass per real second")] public float hoursPerSecond = 0.25f;
    [Range(0f, 0.2f)] public float peristalticWobble = 0.05f;

    // Real segment geometry (cm) used by the Python twin — keep in sync with bisc/twin.py
    static readonly float[] SegStartCm = { 0f, 25f, 45f, 645f };
    static readonly float[] SegLenCm = { 25f, 20f, 600f, 150f };

    TwinPayload data;
    float simHour;

    void Start()
    {
        string path = Path.Combine(Application.streamingAssetsPath, "twin.json");
        if (!File.Exists(path)) { Debug.LogError("twin.json not found — run scripts/export_twin_json.py"); enabled = false; return; }
        data = JsonUtility.FromJson<TwinPayload>(File.ReadAllText(path));
    }

    void Update()
    {
        if (data == null || data.t_h.Length < 2) return;
        simHour += Time.deltaTime * hoursPerSecond;
        float tEnd = data.t_h[data.t_h.Length - 1];
        if (simHour > tEnd) simHour = 0f;

        int i = FindIndex(simHour);
        int s = Mathf.Clamp(data.segment_index[i], 0, 3);
        float frac = Mathf.Clamp01((data.position_cm[i] - SegStartCm[s]) / SegLenCm[s]);
        Vector3 p = Vector3.Lerp(segmentStart[s].position, segmentEnd[s].position, frac);
        // small sideways oscillation driven by the simulated contraction pressure
        Vector3 side = Vector3.Cross((segmentEnd[s].position - segmentStart[s].position).normalized, Vector3.up);
        capsule.position = p + side * (Mathf.Sin(Time.time * 6f) * peristalticWobble * Mathf.Clamp01(data.pressure_pa[i] / 500f));
    }

    int FindIndex(float h)
    {
        int lo = 0, hi = data.t_h.Length - 1;
        while (lo < hi) { int mid = (lo + hi) / 2; if (data.t_h[mid] < h) lo = mid + 1; else hi = mid; }
        return lo;
    }

    void OnGUI()
    {
        if (data == null) return;
        int i = FindIndex(simHour);
        GUI.Label(new Rect(12, 10, 700, 24),
            $"t = {simHour:F2} h   segment: {data.segments[Mathf.Clamp(data.segment_index[i], 0, data.segments.Length - 1)].segment}   pH {data.ph[i]:F1}   {data.pressure_pa[i]:F0} Pa   meal: {data.meal} (GDF x{data.gdf})");
    }
}
