const STORAGE_KEY = 'ai-plant-health:people:v1'
const EMAIL_PATTERN = /^[^\s@.]+(?:\.[^\s@.]+)*@[^\s@.]+(?:\.[^\s@.]+)+$/

export function isValidEmail(email) {
  return EMAIL_PATTERN.test(email)
}

export function loadPeople() {
  try {
    const stored = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || '[]')
    if (!Array.isArray(stored)) return []

    const seenEmails = new Set()
    const seenIds = new Set()
    return stored.flatMap(person => {
      if (!person || typeof person !== 'object' || Array.isArray(person) ||
          typeof person.id !== 'string' || typeof person.name !== 'string' ||
          typeof person.email !== 'string') return []

      const name = person.name.trim()
      const email = person.email.trim()
      const emailKey = email.toLowerCase()
      if (!person.id.trim() || seenIds.has(person.id) || !name || name.length > 100 || email.length > 254 ||
          !isValidEmail(email) || seenEmails.has(emailKey)) return []

      seenIds.add(person.id)
      seenEmails.add(emailKey)
      return [{ id: person.id, name, email }]
    })
  } catch {
    return []
  }
}

export function savePeople(people) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(people))
    return true
  } catch {
    return false
  }
}
