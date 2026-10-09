import { useEffect, useState } from 'react'
import { Search, UsersRound } from 'lucide-react'
import PersonForm from '../components/people/PersonForm.jsx'
import PeopleTable from '../components/people/PeopleTable.jsx'
import { isValidEmail } from '../utils/peopleStorage.js'
import { getApiError, peopleApi } from '../services/api.js'

const emptyForm = { name: '', email: '' }

export default function People() {
  const [people, setPeople] = useState([])
  const [form, setForm] = useState(emptyForm)
  const [errors, setErrors] = useState({})
  const [editingId, setEditingId] = useState(null)
  const [pendingDeleteId, setPendingDeleteId] = useState(null)
  const [viewedPersonId, setViewedPersonId] = useState(null)
  const [personPlants, setPersonPlants] = useState([])
  const [query, setQuery] = useState('')
  const [notice, setNotice] = useState(null)

  useEffect(() => {
    let active = true
    peopleApi.list().then(data => { if (active) setPeople(data) }).catch(error => { if (active) setNotice({ type: 'error', text: getApiError(error) }) })
    return () => { active = false }
  }, [])

  const search = query.trim().toLowerCase()
  const visiblePeople = people.filter(person =>
    person.name.toLowerCase().includes(search) || person.email.toLowerCase().includes(search),
  )

  function change(event) {
    const { name, value } = event.target
    setForm(current => ({ ...current, [name]: value }))
    setErrors(current => ({ ...current, [name]: '' }))
  }

  function resetForm() {
    setForm(emptyForm)
    setEditingId(null)
    setErrors({})
  }

  async function submit(event) {
    event.preventDefault()
    const name = form.name.trim()
    const email = form.email.trim()
    const nextErrors = {}
    if (!name) nextErrors.name = 'Please enter a full name.'
    else if (name.length > 100) nextErrors.name = 'Use 100 characters or fewer.'
    if (!email) nextErrors.email = 'Please enter an email address.'
    else if (email.length > 254 || !isValidEmail(email)) nextErrors.email = 'Enter a valid email address.'
    else if (people.some(person => person.id !== editingId && person.email.toLowerCase() === email.toLowerCase())) nextErrors.email = 'This email address is already saved.'
    setErrors(nextErrors)
    setNotice(null)
    if (Object.keys(nextErrors).length) return

    try {
      const saved = editingId ? await peopleApi.update(editingId, { name, email }) : await peopleApi.create({ name, email })
      setPeople(current => editingId ? current.map(person => person.id === editingId ? saved : person) : [saved, ...current])
      resetForm()
      setNotice({ type: 'success', text: editingId ? 'Person updated.' : 'Person added.' })
    } catch (error) {
      setNotice({ type: 'error', text: getApiError(error) })
    }
  }

  function edit(person) {
    setEditingId(person.id)
    setForm({ name: person.name, email: person.email })
    setErrors({})
    setNotice(null)
    document.getElementById('person-form')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  async function remove(id) {
    try {
      await peopleApi.remove(id)
      setPeople(current => current.filter(person => person.id !== id))
      setPendingDeleteId(null)
      if (viewedPersonId === id) setViewedPersonId(null)
      if (editingId === id) resetForm()
      setNotice({ type: 'success', text: 'Person deleted.' })
    } catch (error) {
      setNotice({ type: 'error', text: error.response?.status === 409 ? "Reassign this person's plants before deleting them." : getApiError(error) })
    }
  }

  async function viewPlants(id) {
    if (viewedPersonId === id) {
      setViewedPersonId(null)
      return
    }
    try {
      const plants = await peopleApi.plants(id)
      setPersonPlants(plants)
      setViewedPersonId(id)
      setNotice(null)
    } catch (error) {
      setNotice({ type: 'error', text: getApiError(error) })
    }
  }

  return (
    <main>
      <section className="page-hero" aria-labelledby="people-heading">
        <div className="shell page-hero-inner">
          <span className="section-kicker">SIMPLE CONTACT DIRECTORY</span>
          <h1 id="people-heading">People Management</h1>
          <p>Manage people's names and email addresses.</p>
        </div>
      </section>
      <div className="shell page-content">
        <PersonForm form={form} errors={errors} editing={!!editingId} onChange={change} onSubmit={submit} onCancel={resetForm} />
        {notice && <p className={`people-notice ${notice.type}`} role={notice.type === 'error' ? 'alert' : 'status'}>{notice.text}</p>}

        <section className="people-section" aria-labelledby="people-list-heading">
          <div className="people-list-heading">
            <div><span className="section-kicker">SAVED PEOPLE</span><h2 id="people-list-heading">People directory</h2></div>
            <span className="collection-count">{people.length} {people.length === 1 ? 'person' : 'people'}</span>
          </div>
          <div className="people-search"><Search size={18} aria-hidden="true" /><label className="sr-only" htmlFor="people-search">Search people</label><input id="people-search" type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="Search by name or email..." /></div>
          {people.length === 0 ? <div className="people-empty"><UsersRound size={38} aria-hidden="true" /><h3>No people added yet</h3><p>Use the form above to add your first person.</p></div> : visiblePeople.length === 0 ? <div className="people-empty"><Search size={34} aria-hidden="true" /><h3>No matches found</h3><p>Try a different name or email address.</p></div> : <PeopleTable people={visiblePeople} pendingDeleteId={pendingDeleteId} viewedPersonId={viewedPersonId} personPlants={personPlants} onViewPlants={viewPlants} onEdit={edit} onDelete={setPendingDeleteId} onCancelDelete={() => setPendingDeleteId(null)} onConfirmDelete={remove} />}
        </section>
      </div>
    </main>
  )
}
