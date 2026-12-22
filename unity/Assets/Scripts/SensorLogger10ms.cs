using System.IO;
using System.Text;
using UnityEngine;

/// Logs capsule kinematics every 10 ms (the Level-3 time step) to a CSV that Python can validate.
/// Output: <persistentDataPath>/capsule_log.csv   columns: t_s,x,y,z,speed_mps,accel_g
public class SensorLogger10ms : MonoBehaviour
{
    public Rigidbody body;
    StringBuilder sb = new StringBuilder("t_s,x,y,z,speed_mps,accel_g\n");
    Vector3 lastVel;

    void Awake() { Time.fixedDeltaTime = 0.01f; }   // 10 ms physics step

    void FixedUpdate()
    {
        if (body == null) return;
        Vector3 v = body.linearVelocity;
        float aG = ((v - lastVel) / Time.fixedDeltaTime).magnitude / 9.81f;
        lastVel = v;
        Vector3 p = body.position;
        sb.AppendFormat("{0:F3},{1:F4},{2:F4},{3:F4},{4:F4},{5:F4}\n", Time.time, p.x, p.y, p.z, v.magnitude, aG);
    }

    void OnApplicationQuit()
    {
        File.WriteAllText(Path.Combine(Application.persistentDataPath, "capsule_log.csv"), sb.ToString());
    }
}
