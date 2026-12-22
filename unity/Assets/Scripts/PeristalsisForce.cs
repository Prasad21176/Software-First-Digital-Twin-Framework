using UnityEngine;

/// Optional physics mode: drives a Rigidbody capsule with a sinusoidal peristaltic force.
/// Use this to compare the physics-engine motion against the analytic twin (Level 2 validation).
[RequireComponent(typeof(Rigidbody))]
public class PeristalsisForce : MonoBehaviour
{
    public Vector3 tractDirection = Vector3.forward;
    public float baseForce = 0.02f;          // N — assumption, calibrate against published bolus forces
    public float waveAmplitude = 0.03f;      // N
    public float contractionsPerMinute = 3f; // stomach ≈ 3 cpm (assumption)
    public float dragCoefficient = 1.5f;

    Rigidbody rb;
    void Awake() { rb = GetComponent<Rigidbody>(); rb.useGravity = true; rb.linearDamping = dragCoefficient; }

    void FixedUpdate()
    {
        float wave = Mathf.Sin(2f * Mathf.PI * (contractionsPerMinute / 60f) * Time.time);
        rb.AddForce(tractDirection.normalized * (baseForce + waveAmplitude * wave), ForceMode.Force);
    }
}
