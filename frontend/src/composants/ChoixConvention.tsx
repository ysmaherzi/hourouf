import { useQuery } from '@tanstack/react-query'
import { requetes, type Convention, type Regles } from '@/api/client'
import { Choix } from './divers'

const TEXTES: Record<string, string> = {
  'hafs-uthmani': 'Ḥafṣ, uthmani',
  'hafs-imlai': 'Ḥafṣ, imlāʾī',
  warsh: 'Warsh',
}
export const nomTexte = (code: string) => TEXTES[code] ?? code

const HAMZA = [
  ['support', 'Lettre qui la porte'],
  ['distincte', 'Lettre à part (ء)'],
  ['alif', 'Comptée alif'],
] as const
const MARBUTA = [
  ['ta', 'Comptée ت'],
  ['ha', 'Comptée ه'],
] as const
const COMPTE = [
  ['non', 'Non compté'],
  ['oui', 'Compté'],
] as const

export function resumeConvention(c: Convention): string {
  const { hamza, alif_suscrit, ta_marbuta, basmala } = c.regles
  return [
    nomTexte(c.texte),
    `hamza : ${HAMZA.find(([v]) => v === hamza)![1].toLowerCase()}`,
    alif_suscrit && 'alif suscrit compté',
    ta_marbuta === 'ha' && 'ة comptée ه',
    basmala && 'basmala comptée',
  ]
    .filter(Boolean)
    .join(' · ')
}

export function NomConvention({ code }: { code: string | null }) {
  const { data } = useQuery(requetes.conventions)
  const c = data?.find((x) => x.code === code)
  return <span title={code ?? undefined}>{c ? resumeConvention(c) : (code ?? '–')}</span>
}

type Props = { valeur?: string; surChoix: (code: string) => void }

export function ChoixConvention({ valeur, surChoix }: Props) {
  const { data: conventions = [] } = useQuery(requetes.conventions)
  const actuelle = conventions.find((c) => c.code === valeur) ?? conventions[0]
  if (!actuelle) return null
  const { texte, regles } = actuelle
  const textes = [...new Set(conventions.map((c) => c.texte))]
  const memesRegles = (a: Regles, b: Regles) =>
    a.hamza === b.hamza && a.alif_suscrit === b.alif_suscrit && a.ta_marbuta === b.ta_marbuta

  function changer(maj: Partial<Regles>, nouveauTexte = texte) {
    const voulu = { ...regles, ...maj }
    const proches = conventions.filter(
      (c) => c.texte === nouveauTexte && memesRegles(c.regles, voulu),
    )
    // Un texte sans basmala séparée (Warsh) n'a pas de convention qui la compte.
    surChoix((proches.find((c) => c.regles.basmala === voulu.basmala) ?? proches[0]).code)
  }
  const avecBasmala = conventions.some((c) => c.texte === texte && c.regles.basmala)

  return (
    <div className="flex flex-wrap gap-3">
      <Choix
        nom="Texte"
        id="conv-texte"
        valeur={texte}
        options={textes.map((t) => [t, nomTexte(t)] as const)}
        surChoix={(t) => changer({}, t)}
      />
      <Choix
        nom="Hamza"
        id="conv-hamza"
        valeur={regles.hamza}
        options={HAMZA}
        surChoix={(hamza) => changer({ hamza })}
      />
      <Choix
        nom="Alif suscrit"
        id="conv-alif"
        valeur={regles.alif_suscrit ? 'oui' : 'non'}
        options={COMPTE}
        surChoix={(v) => changer({ alif_suscrit: v === 'oui' })}
      />
      <Choix
        nom="Tāʾ marbūṭa"
        id="conv-marbuta"
        valeur={regles.ta_marbuta}
        options={MARBUTA}
        surChoix={(ta_marbuta) => changer({ ta_marbuta })}
      />
      {avecBasmala && (
        <Choix
          nom="Basmala"
          id="conv-basmala"
          valeur={regles.basmala ? 'oui' : 'non'}
          options={[
            ['non', 'Non comptée'],
            ['oui', 'Comptée'],
          ]}
          surChoix={(v) => changer({ basmala: v === 'oui' })}
        />
      )}
    </div>
  )
}
