import { useEffect, useState } from 'react'
import { NotebookPen, Plus, Sprout } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import PlantCard from '../components/PlantCard.jsx'
import { plantTypes } from '../plantTypes.js'
import { getApiError, peopleApi, plantsApi } from '../services/api.js'

const emptyForm = { person_id: '', name: '', type: '', location: '', notes: '' }

function validate(form) {
  const errors = {}
  if (!form.person_id) errors.person_id = 'Please select a plant owner.'
  if (!form.name) errors.name = 'Please enter a plant name.'
  if (!form.type) errors.type = 'Please select a plant type.'
  if (form.name.length > 100) errors.name = 'Use 100 characters or fewer.'
  if (form.location.length > 150) errors.location = 'Use 150 characters or fewer.'
  if (form.notes.length > 1000) errors.notes = 'Use 1,000 characters or fewer.'
  return errors
}

export default function MyPlant() {
  const navigate = useNavigate()
  const [plants, setPlants] = useState([])
  const [people, setPeople] = useState([])
  const [peopleLoaded, setPeopleLoaded] = useState(false)
  const [ownerFilter, setOwnerFilter] = useState('all')
  const [form, setForm] = useState(emptyForm)
  const [editingId, setEditingId] = useState(null)
  const [viewedId, setViewedId] = useState(null)
  const [pendingDeleteId, setPendingDeleteId] = useState(null)
  const [errors, setErrors] = useState({})
  const [message, setMessage] = useState('')

  useEffect(() => {
    let active = true
    Promise.all([plantsApi.list(), peopleApi.list()]).then(([plantData, peopleData]) => {
      if (active) { setPlants(plantData); setPeople(peopleData) }
    }).catch(error => { if (active) setMessage(getApiError(error)) }).finally(() => { if (active) setPeopleLoaded(true) })
    return () => { active = false }
  }, [])

  const visiblePlants = plants.filter(plant => ownerFilter === 'all' ||
    (ownerFilter === 'unassigned' ? plant.person_id == null : plant.person_id === Number(ownerFilter)))

  function change(event) {
    const { name, value } = event.target
    setForm(current => ({ ...current, [name]: value }))
    setErrors(current => ({ ...current, [name]: '' }))
  }

  function cancel() {
    setForm(emptyForm)
    setEditingId(null)
    setErrors({})
    setMessage('')
  }

  async function submit(event) {
    event.preventDefault()
    const trimmed = Object.fromEntries(Object.entries(form).map(([key, value]) => [key, value.trim()]))
    const nextErrors = validate(trimmed)
    setErrors(nextErrors)
    if (Object.keys(nextErrors).length) return

    try {
      const payload = { ...trimmed, person_id: Number(trimmed.person_id) }
      const saved = editingId ? await plantsApi.update(editingId, payload) : await plantsApi.create(payload)
      setPlants(current => editingId ? current.map(plant => plant.id === editingId ? saved : plant) : [saved, ...current])
      setMessage(editingId ? 'Plant updated.' : 'Plant added to your collection.')
      setEditingId(null)
      setForm(emptyForm)
      setErrors({})
    } catch (error) {
      setMessage(getApiError(error))
    }
  }

  function edit(plant) {
    setEditingId(plant.id)
    setForm({ person_id: plant.person_id == null ? '' : String(plant.person_id), name: plant.name, type: plant.type, location: plant.location || '', notes: plant.notes || '' })
    setErrors({})
    setMessage('')
    document.getElementById('plant-editor')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  async function remove(plant) {
    try {
      await plantsApi.remove(plant.id)
      setPlants(current => current.filter(item => item.id !== plant.id))
      setPendingDeleteId(null)
      if (editingId === plant.id) cancel()
      if (viewedId === plant.id) setViewedId(null)
      setMessage(`${plant.name} was deleted.`)
    } catch (error) {
      setMessage(getApiError(error))
    }
  }

  return (
    <main>
      <section className="page-hero" aria-labelledby="plants-heading">
        <div className="shell page-hero-inner">
          <span className="section-kicker">YOUR LITTLE GARDEN</span>
          <h1 id="plants-heading">My Plant</h1>
          <p>Keep your plant details together and check their health whenever you need to.</p>
        </div>
      </section>
      <div className="shell page-content">
        <section id="plant-editor" className="form-card collection-form" aria-labelledby="editor-heading">
          <div className="form-heading"><div><span className="section-kicker">PLANT COLLECTION</span><h2 id="editor-heading">{editingId ? 'Edit your plant' : 'Add a plant'}</h2><p>A few details make it easier to care for each plant.</p></div><span className="form-badge"><NotebookPen size={22} aria-hidden="true" /></span></div>
          <form onSubmit={submit} noValidate>
            <div className="form-grid">
              <div className="field"><label htmlFor="saved-owner">Plant Owner / Person <span>*</span></label><select id="saved-owner" name="person_id" value={form.person_id} onChange={change} aria-invalid={!!errors.person_id}><option value="">Select an owner</option>{people.map(person => <option key={person.id} value={person.id}>{person.name}</option>)}</select><small className="field-error">{errors.person_id}</small></div>
              <div className="field"><label htmlFor="saved-name">Plant name <span>*</span></label><input id="saved-name" name="name" value={form.name} onChange={change} maxLength="100" placeholder="e.g. Tomato" aria-invalid={!!errors.name} /><small className="field-error">{errors.name}</small></div>
              <div className="field"><label htmlFor="saved-type">Plant type <span>*</span></label><select id="saved-type" name="type" value={form.type} onChange={change} aria-invalid={!!errors.type}><option value="">Select a type</option>{plantTypes.map(type => <option key={type}>{type}</option>)}</select><small className="field-error">{errors.type}</small></div>
              <div className="field"><label htmlFor="saved-location">Location <em>Optional</em></label><input id="saved-location" name="location" value={form.location} onChange={change} maxLength="150" placeholder="e.g. Jaffna, Sri Lanka" aria-invalid={!!errors.location} /><small className="field-error">{errors.location}</small></div>
              <div className="field"><label htmlFor="saved-notes">Notes <em>Optional</em></label><textarea id="saved-notes" name="notes" rows="3" value={form.notes} onChange={change} maxLength="1000" placeholder="e.g. Grows near the kitchen window" aria-invalid={!!errors.notes} /><small className="field-error">{errors.notes}</small></div>
            </div>
            <div className="form-footer"><p>* Required fields</p><div className="form-buttons"><button className="cancel-button" type="button" onClick={cancel}>Cancel</button><button type="submit" disabled={people.length === 0}><Plus size={17} aria-hidden="true" /> {editingId ? 'Save Changes' : 'Add Plant'}</button></div></div>
          </form>
          {peopleLoaded && people.length === 0 && <p className="collection-message" role="status">Please add a person before adding a plant.</p>}
          {message && <p className="collection-message" role={message.includes('could not') ? 'alert' : 'status'}>{message}</p>}
        </section>

        <section className="collection-section" aria-labelledby="collection-heading">
          <div className="collection-heading"><div><span className="section-kicker">GROWING WITH YOU</span><h2 id="collection-heading">My plant collection</h2></div><span className="collection-count">{plants.length} {plants.length === 1 ? 'plant' : 'plants'}</span></div>
          <div className="field owner-filter"><label htmlFor="owner-filter">Filter by person</label><select id="owner-filter" value={ownerFilter} onChange={event => setOwnerFilter(event.target.value)}><option value="all">All plants</option>{people.map(person => <option key={person.id} value={person.id}>{person.name}</option>)}<option value="unassigned">Unassigned legacy plants</option></select></div>
          {plants.length === 0 ? <div className="empty-collection"><Sprout size={38} aria-hidden="true" /><h3>Your collection starts here</h3><p>Add your first plant above to keep its details close at hand.</p></div> : visiblePlants.length === 0 ? <div className="empty-collection"><Sprout size={38} aria-hidden="true" /><h3>No plants for this person</h3></div> :
            <div className="collection-grid">{visiblePlants.map(plant => <PlantCard key={plant.id} plant={plant} expanded={viewedId === plant.id} deletePending={pendingDeleteId === plant.id} onView={() => setViewedId(current => current === plant.id ? null : plant.id)} onEdit={() => edit(plant)} onDelete={() => setPendingDeleteId(plant.id)} onCancelDelete={() => setPendingDeleteId(null)} onConfirmDelete={() => remove(plant)} onCheck={() => navigate('/plant-check', { state: { plant } })} />)}</div>}
        </section>
      </div>
    </main>
  )
}
