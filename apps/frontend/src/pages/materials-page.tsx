// Sample page proving the generated client works; replaced by the dashboard.
import { useListMaterials } from '@magna/queries'

export const MaterialsPage = () => {
  const { data: materials, isPending, isError } = useListMaterials()

  if (isPending) {
    return <p role="status">{'…'}</p>
  }

  if (isError) {
    return <p role="alert">{'⚠'}</p>
  }

  return (
    <ul className="space-y-1 font-mono text-sm">
      {materials.map((material) => (
        <li key={material.id}>
          {`${material.id} · min ${material.min} · max ${material.max} · ${material.stacks_full} stacks`}
        </li>
      ))}
    </ul>
  )
}
