import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react'
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { Box, LoaderCircle } from 'lucide-react'
import type { AssetStats, Fort, ViewIndex } from './data'

export type ModelActions = { zoom: (scale: number) => void; reset: () => void; capture: () => void }
type Props = { fort: Fort; stats: AssetStats; active: ViewIndex; clay: boolean; onBack: () => void; onReady: (ready: boolean) => void }
type SceneState = { camera: THREE.PerspectiveCamera; controls: OrbitControls; renderer: THREE.WebGLRenderer; model: THREE.Group | null; reset: () => void }

const ModelStage = forwardRef<ModelActions, Props>(function ModelStage({ fort, stats, active, clay, onBack, onReady }, ref) {
  const host = useRef<HTMLDivElement>(null)
  const api = useRef<SceneState | null>(null)
  const latest = useRef({ active, clay, onReady })
  latest.current = { active, clay, onReady }
  const [progress, setProgress] = useState<number | null>(0)
  const [failed, setFailed] = useState(false)

  useImperativeHandle(ref, () => ({
    zoom(factor) {
      const s = api.current
      if (!s) return
      const v = s.camera.position.clone().sub(s.controls.target)
      v.setLength(THREE.MathUtils.clamp(v.length() * factor, s.controls.minDistance, s.controls.maxDistance))
      s.camera.position.copy(s.controls.target).add(v)
      s.controls.update()
    },
    reset() { api.current?.reset() },
    capture() {
      const canvas = api.current?.renderer.domElement
      if (!canvas) return
      canvas.toBlob(blob => {
        if (!blob) return
        const url = URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = url; link.download = `${fort.id}-model-view-${active + 1}.png`; link.click()
        setTimeout(() => URL.revokeObjectURL(url), 2000)
      })
    },
  }), [active, fort.id])

  useEffect(() => {
    const container = host.current
    if (!container) return
    let alive = true
    let renderer: THREE.WebGLRenderer
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' })
    } catch {
      setFailed(true); return
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.65))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.02
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    container.appendChild(renderer.domElement)
    renderer.domElement.setAttribute('aria-label', `Interactive ${fort.title} model. Drag to orbit, scroll to zoom, or shift-drag to pan.`)
    const scene = new THREE.Scene()
    scene.background = new THREE.Color('#d5c7ae')
    scene.fog = new THREE.FogExp2('#d5c6ad', 0.000122)
    const skyMaterial = new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false,
      vertexShader: 'varying vec3 vPosition; void main(){vPosition=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
      fragmentShader: 'varying vec3 vPosition;void main(){vec3 dir=normalize(vPosition);float h=clamp(dir.y,0.0,1.0);vec3 color=mix(vec3(0.76,0.62,0.45),vec3(0.23,0.39,0.53),pow(h,0.48));float glow=pow(max(0.0,dot(dir,normalize(vec3(-0.76,0.17,-0.51)))),26.0);color+=vec3(0.55,0.32,0.11)*glow;gl_FragColor=vec4(color,1.0);\n#include <colorspace_fragment>\n}',
    })
    const skyGeometry = new THREE.SphereGeometry(30000, 32, 16)
    scene.add(new THREE.Mesh(skyGeometry, skyMaterial))
    const camera = new THREE.PerspectiveCamera(35, 1, 0.35, 46000)
    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true; controls.dampingFactor = 0.085
    controls.minDistance = 5; controls.maxDistance = 4500
    controls.maxPolarAngle = Math.PI * 0.487; controls.rotateSpeed = 0.65
    const hemi = new THREE.HemisphereLight(0xfff2da, 0x929e88, 1.45)
    scene.add(hemi)
    const sun = new THREE.DirectionalLight(0xffdfb7, 2.55)
    sun.position.set(-700, 1280, -330); sun.target.position.set(0, 430, 0)
    sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048)
    Object.assign(sun.shadow.camera, { left: -1520, right: 1520, top: 1300, bottom: -1300, far: 4200 })
    sun.shadow.normalBias = 0.12; sun.shadow.bias = -0.00015
    scene.add(sun, sun.target)
    const clayMaterial = new THREE.MeshStandardMaterial({ color: '#b6a68a', roughness: 0.98 })
    const reset = () => {
      const p = stats.cameras[latest.current.active]
      camera.position.fromArray(p.position); controls.target.fromArray(p.target)
      controls.update(); controls.saveState()
    }
    const s: SceneState = { camera, controls, renderer, model: null, reset }
    api.current = s; reset()
    const resize = () => {
      const { width, height } = container.getBoundingClientRect()
      renderer.setSize(width, height); camera.aspect = width / Math.max(height, 1); camera.updateProjectionMatrix()
    }
    const observer = new ResizeObserver(resize); observer.observe(container); resize()
    const disposeModel = (root: THREE.Group) => {
      const geometries = new Set<THREE.BufferGeometry>()
      const materials = new Set<THREE.Material>()
      const textures = new Set<THREE.Texture>()
      root.traverse(node => {
        if (!(node instanceof THREE.Mesh)) return
        geometries.add(node.geometry)
        const mat = node.userData.atlasOriginalMaterial || node.material
        ;(Array.isArray(mat) ? mat : [mat]).forEach(m => materials.add(m))
      })
      materials.forEach(m => { Object.values(m).forEach(v => { if (v instanceof THREE.Texture) textures.add(v) }); m.dispose() })
      textures.forEach(t => { t.dispose(); const image = t.source?.data; if (typeof ImageBitmap !== 'undefined' && image instanceof ImageBitmap) image.close() })
      geometries.forEach(g => g.dispose())
    }
    new GLTFLoader().load('/assets/rajgad_fort_historical.glb', gltf => {
      if (!alive) { disposeModel(gltf.scene); return }
      s.model = gltf.scene
      gltf.scene.traverse(obj => {
        if (!(obj instanceof THREE.Mesh)) return
        obj.castShadow = true; obj.receiveShadow = true
        obj.userData.atlasOriginalMaterial = obj.material
        obj.userData.atlasClay = clayMaterial
        if (latest.current.clay) obj.material = clayMaterial
      })
      scene.add(gltf.scene); reset(); setProgress(null); latest.current.onReady(true)
      renderer.render(scene, camera)
    }, event => {
      if (alive) setProgress(event.total ? Math.min(99, Math.round(event.loaded / event.total * 100)) : 15)
    }, () => { if (alive) { setFailed(true); setProgress(null) } })
    const focusPoint = (event: MouseEvent) => {
      if (!s.model) return
      const rect = container.getBoundingClientRect()
      const ray = new THREE.Raycaster()
      ray.setFromCamera(new THREE.Vector2((event.clientX - rect.left) / rect.width * 2 - 1, -(event.clientY - rect.top) / rect.height * 2 + 1), camera)
      const intersection = ray.intersectObject(s.model, true)[0]
      if (intersection) { controls.target.copy(intersection.point); controls.update() }
    }
    renderer.domElement.addEventListener('dblclick', focusPoint)
    let visible = true
    const visibility = new IntersectionObserver(entries => { visible = entries[0].isIntersecting })
    visibility.observe(container)
    let dirty = true
    const changed = () => { dirty = true }
    controls.addEventListener('change', changed)
    const renderFrame = () => {
      if (!alive || !visible || document.hidden) return
      controls.update()
      if (dirty || s.model?.userData.needsRefresh) {
        renderer.render(scene, camera); dirty = false
        if (s.model) s.model.userData.needsRefresh = false
      }
    }
    renderer.setAnimationLoop(renderFrame)
    const redraw = new ResizeObserver(() => { dirty = true }); redraw.observe(container)
    return () => {
      alive = false; renderer.setAnimationLoop(null); observer.disconnect(); visibility.disconnect(); redraw.disconnect()
      controls.removeEventListener('change', changed); controls.dispose()
      renderer.domElement.removeEventListener('dblclick', focusPoint)
      if (s.model) disposeModel(s.model)
      clayMaterial.dispose(); skyGeometry.dispose(); skyMaterial.dispose(); sun.shadow.map?.dispose(); renderer.dispose(); renderer.domElement.remove(); api.current = null
    }
  }, [stats])

  useEffect(() => { api.current?.reset() }, [active])
  useEffect(() => {
    api.current?.model?.traverse(obj => {
      if (obj instanceof THREE.Mesh) obj.material = clay ? obj.userData.atlasClay : obj.userData.atlasOriginalMaterial
    })
    if (api.current?.model) api.current.model.userData.needsRefresh = true
  }, [clay])

  return <div className="model-stage" ref={host} data-ready={progress === null && !failed}>
    {failed ? <div className="model-loading"><Box size={30} /><h3>3D preview unavailable</h3><p>This view needs a browser with WebGL 2. The full GLB is still available to download.</p><button className="button secondary" onClick={onBack}>Return to cinematic view</button></div> : progress !== null && <div className="model-loading"><LoaderCircle className="spin" size={25} /><span>Loading the reconstruction</span><small>{progress}%</small></div>}
  </div>
})
export default ModelStage