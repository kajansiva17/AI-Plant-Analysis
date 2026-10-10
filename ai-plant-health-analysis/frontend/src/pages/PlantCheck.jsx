import { useLocation } from 'react-router-dom'
import PlantAnalysisForm from '../components/PlantAnalysisForm.jsx'

export default function PlantCheck() {
  const location = useLocation()
  const plant = location.state?.plant || null

  return (
    <main>
      <section className="page-hero" aria-labelledby="check-heading">
        <div className="shell page-hero-inner">
          <span className="section-kicker">A CLOSER LOOK</span>
          <h1 id="check-heading">Plant Check</h1>
          <p>Describe what you see and get careful, educational suggestions for your plant.</p>
        </div>
      </section>
      <div className="shell page-content">
        {plant && <p className="prefill-note">Details for <strong>{plant.name}</strong> are filled in. Add a description or plant image below to begin.</p>}
        <PlantAnalysisForm key={plant?.id || 'new'} initialPlant={plant} />
      </div>
    </main>
  )
}
