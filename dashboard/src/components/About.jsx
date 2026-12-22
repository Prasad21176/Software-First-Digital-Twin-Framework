import { Icon } from './Icons'

export default function About() {
  return (
    <div>
      <section className="research-hero">
        <span className="login-kicker">Preclinical · In-Silico Research Architecture</span>
        <h2>Software-First Digital Twin Framework for an Ingestible Sensor System</h2>
        <p>
          Investigating medication adherence verification, gastrointestinal transit modelling, and personalised polypill pharmacokinetics prior to hardware fabrication and clinical piloting.
        </p>
      </section>

      <div className="two-col">
        <section className="card">
          <div className="card-header">
            <div>
              <h3>What this platform is</h3>
              <p className="card-sub">Scope, research boundaries, and preclinical framing</p>
            </div>
            <span className="chip info">In-Silico Prototype</span>
          </div>
          <p>
            A <b>software-first, preclinical, in-silico</b> framework for an ingestible multi-sensor smart chip (BISC): a synthetic sensor simulator, a five-parameter fusion detector with sham-event handling, a three-level GI-transit digital twin, an LSTM pharmacokinetic predictor, and a privacy-by-design cloud console.
          </p>
          <div className="banner" style={{ marginTop: 14 }}>
            <Icon name="alert" size={18} />
            <span>
              <b>It is not</b> a medical device, a clinical decision-support tool, or a regulatory-cleared adherence tracker. All patients are synthetic. Chip fabrication, clinical piloting and regulatory submission are future work outside this research.
            </span>
          </div>
        </section>

        <section className="card">
          <div className="card-header">
            <div>
              <h3>Seven-layer stack</h3>
              <p className="card-sub">End-to-end software architecture from sensor physics to cloud UI</p>
            </div>
            <span className="chip">7 Layers</span>
          </div>
          <ol className="plain">
            <li><b>Algorithm design &amp; simulation</b> — <code>bisc/simulator.py</code></li>
            <li><b>Digital twin</b> — <code>bisc/twin.py</code> (+ Unity visualisation)</li>
            <li><b>AI model training</b> — <code>bisc/lstm_model.py</code></li>
            <li><b>Cloud backend</b> — FastAPI / AWS IoT Core → Lambda → DynamoDB / TimescaleDB</li>
            <li><b>Frontend &amp; dashboard</b> — React + D3 (this app)</li>
            <li><b>Integration &amp; testing</b> — pytest · Vitest · k6 · OWASP ZAP</li>
            <li><b>Hardware abstraction layer</b> — TensorFlow Lite Micro on nRF52840</li>
          </ol>
        </section>
      </div>
    </div>
  )
}
