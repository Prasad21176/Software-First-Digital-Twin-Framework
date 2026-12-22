using System;

// Mirrors the JSON produced by scripts/export_twin_json.py and GET /api/twin.
// JsonUtility ignores JSON fields that are not declared here.
[Serializable] public class TwinSegment { public string segment; public float enter_h; public float leave_h; }

[Serializable]
public class TwinPayload
{
    public string meal;
    public float gdf;
    public TwinSegment[] segments;
    public float[] t_h;
    public float[] position_cm;
    public int[] segment_index;
    public float[] pressure_pa;
    public float[] ph;
}
