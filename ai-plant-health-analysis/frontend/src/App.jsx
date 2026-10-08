import { useEffect } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import Navbar from './components/Navbar.jsx'
import Home from './pages/Home.jsx'
import People from './pages/People.jsx'
import MyPlant from './pages/MyPlant.jsx'
import PlantCheck from './pages/PlantCheck.jsx'

export default function App() {
  const { pathname } = useLocation()

  useEffect(() => { window.scrollTo(0, 0) }, [pathname])

  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/people" element={<People />} />
        <Route path="/my-plants" element={<MyPlant />} />
        <Route path="/plant-check" element={<PlantCheck />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <footer className="site-footer"><div className="shell">AI Plant Health <span>•</span> Made for curious growers</div></footer>
    </>
  )
}
