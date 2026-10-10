import assert from 'node:assert/strict'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { createServer } from 'vite'

const server = await createServer({ server: { middlewareMode: true }, appType: 'custom' })
try {
  const { default: AnalysisResult } = await server.ssrLoadModule('/src/components/AnalysisResult.jsx')
  const result = {
    plant_name: 'Tomato',
    plant_type: 'Vegetable',
    location: null,
    possible_issue: 'Possible watering stress',
    explanation: 'Several causes are possible.',
    care_suggestions: ['Check soil.', 'Adjust watering.', 'Watch growth.'],
    expert_advice: 'Ask an expert if symptoms spread.',
    disclaimer: 'Educational information only.',
  }
  const html = renderToStaticMarkup(React.createElement(AnalysisResult, { result }))
  for (const expected of [
    'Possible issue', 'Possible watering stress', 'Several causes are possible.',
    'Care suggestions', 'Check soil.', 'Adjust watering.', 'Watch growth.',
    'When to ask an expert', 'Ask an expert if symptoms spread.',
  ]) {
    assert.ok(html.includes(expected), `Missing rendered text: ${expected}`)
  }
  assert.equal((html.match(/<li/g) || []).length, 3)
  const imageHtml = renderToStaticMarkup(React.createElement(AnalysisResult, { result: { ...result, image_url: 'http://localhost:8000/api/plant-checks/1/image', symptom: 'Yellow leaves' } }))
  assert.ok(imageHtml.includes('Plant analyzed in this check'))
  assert.ok(imageHtml.includes('Your description:'))
  assert.ok(!html.includes('Plant analyzed in this check'))
  assert.equal(renderToStaticMarkup(React.createElement(AnalysisResult, { result: null })), '')
  const { default: PlantAnalysisForm } = await server.ssrLoadModule('/src/components/PlantAnalysisForm.jsx')
  const formHtml = renderToStaticMarkup(React.createElement(PlantAnalysisForm))
  assert.ok(formHtml.includes('Saved plant'))
  assert.ok(formHtml.includes('Plant image'))
  assert.ok(formHtml.includes('Describe Your Plant Problem'))
  assert.ok(formHtml.includes('Example: My rose plant leaves'))
  assert.ok(formHtml.includes('Plant image <em>Optional</em>'))
  const { default: PeopleTable } = await server.ssrLoadModule('/src/components/people/PeopleTable.jsx')
  const peopleHtml = renderToStaticMarkup(React.createElement(PeopleTable, {
    people: [{ id: 1, name: 'Owner', email: 'owner@example.com', plant_count: 1 }],
    viewedPersonId: 1,
    personPlants: [{ id: 2, name: 'Rose', type: 'Flower' }],
  }))
  assert.ok(peopleHtml.includes('Hide Plants'))
  assert.ok(peopleHtml.includes('Rose'))
  const { default: MyPlant } = await server.ssrLoadModule('/src/pages/MyPlant.jsx')
  const myPlantHtml = renderToStaticMarkup(React.createElement(MemoryRouter, null, React.createElement(MyPlant)))
  assert.ok(myPlantHtml.includes('Plant Owner / Person'))
  assert.ok(myPlantHtml.includes('Filter by person'))
  console.log('Result, plant check, and people rendering checks passed')
} finally {
  await server.close()
}
