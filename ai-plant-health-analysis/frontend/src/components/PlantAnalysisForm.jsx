import { useEffect, useState } from 'react'
import { analyzeSavedPlant, getApiError, plantChecksApi, plantsApi } from '../services/api.js'
import AnalysisResult from './AnalysisResult.jsx'
import ErrorMessage from './ErrorMessage.jsx'
import LoadingSpinner from './LoadingSpinner.jsx'
import { plantTypes } from '../plantTypes.js'

const initialForm = { plant_name: '', plant_type: '', location: '', symptom: '' }
const maxImageMb = Number(import.meta.env.VITE_MAX_IMAGE_MB || 10)

function validate(form, plantId, image) {
  const errors = {}
  if (!plantId) errors.plant_id = 'Please select a saved plant.'
  if (!image && !form.symptom) errors.input = 'Please upload a plant image or describe your plant problem.'
  if (image && !['image/jpeg', 'image/png', 'image/webp'].includes(image.type)) errors.image = 'Use a JPEG, PNG, or WebP image.'
  else if (image && image.size > maxImageMb * 1024 * 1024) errors.image = `The image must be ${maxImageMb} MB or smaller.`
  if (!form.plant_name) errors.plant_name = 'Please enter a plant name.'
  if (!form.plant_type) errors.plant_type = 'Please select a plant type.'
  if (form.plant_name.length > 100) errors.plant_name = 'Use 100 characters or fewer.'
  if (form.location.length > 150) errors.location = 'Use 150 characters or fewer.'
  if (form.symptom.length > 2000) errors.symptom = 'Use 2,000 characters or fewer.'
  return errors
}

function validResponse(data) {
  return data && ['plant_name', 'plant_type', 'possible_issue', 'explanation', 'expert_advice', 'disclaimer'].every(key => typeof data[key] === 'string') && Array.isArray(data.care_suggestions) && data.care_suggestions.length === 3 && data.care_suggestions.every(item => typeof item === 'string')
}

export default function PlantAnalysisForm({ initialPlant = null }) {
  const [plants, setPlants] = useState([])
  const [selectedPlantId, setSelectedPlantId] = useState(initialPlant?.id ? String(initialPlant.id) : '')
  const [image, setImage] = useState(null)
  const [preview, setPreview] = useState(null)
  const [history, setHistory] = useState([])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [plantsLoaded, setPlantsLoaded] = useState(false)
  const [form, setForm] = useState(() => ({
    ...initialForm,
    plant_name: initialPlant?.name || '',
    plant_type: initialPlant?.type || '',
    location: initialPlant?.location || '',
  }))
  const [errors, setErrors] = useState({})
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [apiError, setApiError] = useState('')

  useEffect(() => {
    if (!image) { setPreview(null); return }
    const url = URL.createObjectURL(image)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [image])

  useEffect(() => {
    let active = true
    plantsApi.list().then(data => { if (active) setPlants(data) }).catch(error => { if (active) setApiError(getApiError(error)) }).finally(() => { if (active) setPlantsLoaded(true) })
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (!selectedPlantId) { setHistory([]); return }
    let active = true
    setHistoryLoading(true)
    plantChecksApi.list(Number(selectedPlantId)).then(data => { if (active) setHistory(data) }).catch(error => { if (active) setApiError(getApiError(error)) }).finally(() => { if (active) setHistoryLoading(false) })
    return () => { active = false }
  }, [selectedPlantId])

  function selectPlant(event) {
    const id = event.target.value
    const plant = plants.find(item => item.id === Number(id))
    setSelectedPlantId(id)
    setForm(current => ({ ...current, plant_name: plant?.name || '', plant_type: plant?.type || '', location: plant?.location || '' }))
    setImage(null)
    setResult(null)
    setErrors({})
    setApiError('')
  }

  function change(event) {
    const { name, value } = event.target
    setForm(previous => ({ ...previous, [name]: value }))
    setErrors(previous => ({ ...previous, [name]: '', input: '' }))
  }

  async function submit(event) {
    event.preventDefault()
    if (loading) return
    const trimmed = Object.fromEntries(Object.entries(form).map(([key, value]) => [key, value.trim()]))
    const validationErrors = validate(trimmed, selectedPlantId, image)
    setErrors(validationErrors)
    setApiError('')
    setResult(null)
    if (Object.keys(validationErrors).length) return
    setLoading(true)
    try {
      const data = await analyzeSavedPlant(Number(selectedPlantId), trimmed.symptom, image)
      if (!validResponse(data)) throw new Error('INVALID_RESPONSE')
      setResult({ ...data, symptom: trimmed.symptom, image_url: image && data.check_id ? plantChecksApi.imageUrl(data.check_id) : null })
      setForm(current => ({ ...current, symptom: '' }))
      setImage(null)
      plantChecksApi.list(Number(selectedPlantId)).then(setHistory).catch(error => setApiError(getApiError(error)))
    } catch (error) {
      setApiError(error.message === 'INVALID_RESPONSE' ? 'The analysis response was incomplete. Please try again.' : getApiError(error))
    } finally {
      setLoading(false)
    }
  }

  return <>
    <section className="form-card" aria-labelledby="form-heading">
      <div className="form-heading"><div><span className="section-kicker">PLANT CHECK</span><h2 id="form-heading">Tell us about your plant</h2><p>Share what you notice. We’ll help you explore possible causes and next steps.</p></div><span className="form-badge">01 / 02</span></div>
      <form onSubmit={submit} noValidate>
        <div className="form-grid">
          <div className="field full"><label htmlFor="saved-plant-check">Saved plant <span>*</span></label><select id="saved-plant-check" value={selectedPlantId} onChange={selectPlant} aria-invalid={!!errors.plant_id}><option value="">Select a plant</option>{plants.map(plant => <option key={plant.id} value={plant.id}>{plant.name} — {plant.owner_name || 'Unassigned'}</option>)}</select><small className="field-error">{errors.plant_id}</small></div>
          <div className="field"><label htmlFor="plant_name">Plant name <span>*</span></label><input id="plant_name" name="plant_name" placeholder="e.g. Tomato" value={form.plant_name} readOnly aria-invalid={!!errors.plant_name} aria-describedby={errors.plant_name ? 'plant_name_error' : undefined} /><small id="plant_name_error" className="field-error">{errors.plant_name}</small></div>
          <div className="field"><label htmlFor="plant_type">Plant type <span>*</span></label><select id="plant_type" name="plant_type" value={form.plant_type} disabled aria-invalid={!!errors.plant_type} aria-describedby={errors.plant_type ? 'plant_type_error' : undefined}><option value="">Select a type</option>{plantTypes.map(type => <option key={type}>{type}</option>)}</select><small id="plant_type_error" className="field-error">{errors.plant_type}</small></div>
          <div className="field full"><label htmlFor="location">Location <em>Optional</em></label><input id="location" name="location" placeholder="e.g. Jaffna, Sri Lanka" value={form.location} readOnly aria-invalid={!!errors.location} aria-describedby={errors.location ? 'location_error' : undefined} /><small id="location_error" className="field-error">{errors.location}</small></div>
          <div className="field full"><label htmlFor="symptom">Describe Your Plant Problem <em>Optional</em></label><textarea id="symptom" name="symptom" rows="5" placeholder="Example: My rose plant leaves are turning yellow and developing brown spots. I water the plant every day." value={form.symptom} onChange={change} aria-invalid={!!errors.symptom} aria-describedby={errors.symptom ? 'symptom_error' : undefined} /><small id="symptom_error" className="field-error">{errors.symptom}</small></div>
          <div className="field full"><label htmlFor="plant-image">Plant image <em>Optional</em></label><input key={selectedPlantId} id="plant-image" type="file" accept="image/jpeg,image/png,image/webp" onChange={event => { setImage(event.target.files?.[0] || null); event.target.value = ''; setErrors(current => ({ ...current, image: '', input: '' })) }} aria-invalid={!!errors.image} /><small className="field-error">{errors.image}</small><small className="field-error">{errors.input}</small>{preview && <div className="plant-image-preview"><img src={preview} alt="Selected plant preview" /><button type="button" onClick={() => setImage(null)}>Remove image</button></div>}</div>
        </div>
        <div className="form-footer"><p>* Required fields</p><button type="submit" disabled={loading || plants.length === 0}>{loading ? 'Analyzing Plant...' : 'Analyze Plant'} <span aria-hidden="true">→</span></button></div>
      </form>
      {plantsLoaded && plants.length === 0 && <p className="collection-message">Add a plant in My Plant before checking its health.</p>}
      <ErrorMessage message={apiError} />
      {loading && <LoadingSpinner />}
    </section>
    <AnalysisResult result={result} />
    {selectedPlantId && <section className="collection-section" aria-labelledby="check-history-heading">
      <div className="collection-heading"><div><span className="section-kicker">PAST CHECKS</span><h2 id="check-history-heading">Plant check history</h2></div><span className="collection-count">{history.length} {history.length === 1 ? 'check' : 'checks'}</span></div>
      {historyLoading ? <p>Loading previous checks...</p> : history.length === 0 ? <p>No checks for this plant yet.</p> : <div className="check-history-list">{history.map(check => <details className="result-card history-check" key={check.id}>
        <summary>{new Date(check.created_at).toLocaleString()} — {check.possible_issue}</summary>
        {check.image_path && <img src={plantChecksApi.imageUrl(check.id)} alt={`Plant at check ${new Date(check.created_at).toLocaleString()}`} className="history-check-image" />}
        {check.symptom && <p><strong>Symptoms:</strong> {check.symptom}</p>}<p><strong>Explanation:</strong> {check.explanation}</p>
        {check.care_suggestions ? <ol>{check.care_suggestions.map((item, index) => <li key={index}>{item}</li>)}</ol> : <p>Earlier suggestions are unavailable.</p>}
        <p><strong>Expert advice:</strong> {check.expert_advice}</p>
      </details>)}</div>}
    </section>}
  </>
}
