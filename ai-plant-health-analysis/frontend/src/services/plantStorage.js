const STORAGE_KEY = 'ai-plant-health:plants:v1'

function validPlant(plant) {
  return plant && typeof plant === 'object' && !Array.isArray(plant) &&
    typeof plant.id === 'string' && plant.id.length > 0 &&
    typeof plant.name === 'string' && plant.name.trim().length > 0 &&
    typeof plant.type === 'string' && plant.type.trim().length > 0 &&
    (plant.location == null || typeof plant.location === 'string') &&
    (plant.notes == null || typeof plant.notes === 'string')
}

export function loadPlants() {
  try {
    const stored = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || '[]')
    if (!Array.isArray(stored)) return []
    return stored.filter(validPlant).map(plant => ({
      id: plant.id,
      name: plant.name.trim().slice(0, 100),
      type: plant.type.trim().slice(0, 50),
      location: (plant.location || '').trim().slice(0, 150),
      notes: (plant.notes || '').trim().slice(0, 1000),
    }))
  } catch {
    return []
  }
}

export function savePlants(plants) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(plants))
    return true
  } catch {
    return false
  }
}
