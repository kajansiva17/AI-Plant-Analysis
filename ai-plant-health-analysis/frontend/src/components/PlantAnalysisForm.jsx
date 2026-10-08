import { useState } from 'react'
import { analyzePlant, getApiError } from '../services/api.js'
import AnalysisResult from './AnalysisResult.jsx'
import ErrorMessage from './ErrorMessage.jsx'
import LoadingSpinner from './LoadingSpinner.jsx'
import { plantTypes } from '../plantTypes.js'

const initialForm = { plant_name: '', plant_type: '', location: '', symptom: '' }

function validate(form) {
  const errors = {}
  if (!form.plant_name) errors.plant_name = 'Please enter a plant name.'
  if (!form.plant_type) errors.plant_type = 'Please select a plant type.'
  if (!form.symptom) errors.symptom = 'Please describe the symptoms.'
  if (form.plant_name.length > 100) errors.plant_name = 'Use 100 characters or fewer.'
  if (form.location.length > 150) errors.location = 'Use 150 characters or fewer.'
  if (form.symptom.length > 2000) errors.symptom = 'Use 2,000 characters or fewer.'
  return errors
}

function validResponse(data) {
  return data && ['plant_name', 'plant_type', 'possible_issue', 'explanation', 'expert_advice', 'disclaimer'].every(key => typeof data[key] === 'string') && Array.isArray(data.care_suggestions) && data.care_suggestions.length === 3 && data.care_suggestions.every(item => typeof item === 'string')
}

export default function PlantAnalysisForm({ initialPlant = null }) {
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

  function change(event) {
    const { name, value } = event.target
    setForm(previous => ({ ...previous, [name]: value }))
    setErrors(previous => ({ ...previous, [name]: '' }))
  }

  async function submit(event) {
    event.preventDefault()
    if (loading) return
    const trimmed = Object.fromEntries(Object.entries(form).map(([key, value]) => [key, value.trim()]))
    const validationErrors = validate(trimmed)
    setErrors(validationErrors)
    setApiError('')
    setResult(null)
    if (Object.keys(validationErrors).length) return
    setLoading(true)
    try {
      const data = await analyzePlant({ ...trimmed, location: trimmed.location || null })
      if (!validResponse(data)) throw new Error('INVALID_RESPONSE')
      setResult(data)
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
          <div className="field"><label htmlFor="plant_name">Plant name <span>*</span></label><input id="plant_name" name="plant_name" placeholder="e.g. Tomato" value={form.plant_name} onChange={change} aria-invalid={!!errors.plant_name} aria-describedby={errors.plant_name ? 'plant_name_error' : undefined} /><small id="plant_name_error" className="field-error">{errors.plant_name}</small></div>
          <div className="field"><label htmlFor="plant_type">Plant type <span>*</span></label><select id="plant_type" name="plant_type" value={form.plant_type} onChange={change} aria-invalid={!!errors.plant_type} aria-describedby={errors.plant_type ? 'plant_type_error' : undefined}><option value="">Select a type</option>{plantTypes.map(type => <option key={type}>{type}</option>)}</select><small id="plant_type_error" className="field-error">{errors.plant_type}</small></div>
          <div className="field full"><label htmlFor="location">Location <em>Optional</em></label><input id="location" name="location" placeholder="e.g. Jaffna, Sri Lanka" value={form.location} onChange={change} aria-invalid={!!errors.location} aria-describedby={errors.location ? 'location_error' : undefined} /><small id="location_error" className="field-error">{errors.location}</small></div>
          <div className="field full"><label htmlFor="symptom">What symptoms do you notice? <span>*</span></label><textarea id="symptom" name="symptom" rows="5" placeholder="e.g. Lower leaves are turning yellow and curling." value={form.symptom} onChange={change} aria-invalid={!!errors.symptom} aria-describedby={errors.symptom ? 'symptom_error' : undefined} /><small id="symptom_error" className="field-error">{errors.symptom}</small></div>
        </div>
        <div className="form-footer"><p>* Required fields</p><button type="submit" disabled={loading}>{loading ? 'Analyzing Plant...' : 'Analyze Plant'} <span aria-hidden="true">→</span></button></div>
      </form>
      <ErrorMessage message={apiError} />
      {loading && <LoadingSpinner />}
    </section>
    <AnalysisResult result={result} />
  </>
}
