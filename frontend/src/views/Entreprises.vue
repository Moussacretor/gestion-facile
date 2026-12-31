<script setup>
import { computed, ref } from 'vue'
import { useAuthStore } from '../stores/auth'
import { messageErreurApi } from '../services/api'
import { BaseBadge, BaseButton, DataTable, PageHeader, StatePanel, Toast } from '../components/ui/index.js'

defineOptions({ name: 'MesEntreprises' })

const auth = useAuthStore()
const changementEnCours = ref(false)
const erreur = ref('')
const notification = ref('')
const colonnes = [
  { key: 'entreprise_nom', label: 'Entreprise' },
  { key: 'role', label: 'Votre rôle' },
  { key: 'entreprise_id', label: 'Identifiant' },
  { key: 'actions', label: 'Accès', align: 'right' },
]
const appartenances = computed(() => auth.appartenances)

async function activer(entrepriseId) {
  erreur.value = ''
  changementEnCours.value = true
  try {
    await auth.choisirEntreprise(entrepriseId)
    notification.value = `Entreprise active : ${auth.entrepriseActive?.entreprise_nom}.`
  } catch (cause) {
    erreur.value = messageErreurApi(cause)
  } finally {
    changementEnCours.value = false
  }
}
</script>

<template>
  <section class="tenants-page">
    <PageHeader
      title="Mes entreprises"
      description="Consultez vos appartenances actives et choisissez l’espace commercial à ouvrir."
      eyebrow="Espace de travail"
    />

    <StatePanel v-if="erreur" state="error" title="Changement impossible" :message="erreur" />

    <article v-if="auth.entrepriseActive" class="entreprise-active">
      <div>
        <p class="active-eyebrow">ENTREPRISE ACTIVE</p>
        <h2>{{ auth.entrepriseActive.entreprise_nom }}</h2>
        <p>Les modules commerciaux utilisent cette entreprise pour leurs requêtes.</p>
      </div>
      <BaseBadge variant="success" dot>{{ auth.entrepriseActive.role }}</BaseBadge>
    </article>

    <section class="liste-entreprises" aria-label="Entreprises accessibles">
      <h2>Vos appartenances</h2>
      <DataTable
        :columns="colonnes"
        :rows="appartenances"
        row-key="entreprise_id"
        caption="Entreprises auxquelles votre compte appartient"
        empty-title="Aucune entreprise accessible"
        empty-message="Aucune appartenance active n’est disponible pour ce compte."
      >
        <template #cell-role="{ value }"><BaseBadge variant="info">{{ value }}</BaseBadge></template>
        <template #cell-actions="{ row }">
          <BaseBadge v-if="auth.entrepriseActive?.entreprise_id === row.entreprise_id" variant="success" dot>Active</BaseBadge>
          <BaseButton
            v-else
            size="sm"
            variant="secondary"
            :loading="changementEnCours"
            :disabled="changementEnCours"
            @click="activer(row.entreprise_id)"
          >Utiliser</BaseButton>
        </template>
      </DataTable>
    </section>

    <Toast :show="Boolean(notification)" :message="notification" @dismiss="notification = ''" />
  </section>
</template>

<style scoped>
.tenants-page { display: grid; gap: 1.35rem; }
.entreprise-active { display: flex; min-width: 0; align-items: center; justify-content: space-between; gap: 1rem; padding: 1.2rem 1.35rem; border: 1px solid #cfe4d5; border-radius: var(--gf-radius-md); background: #f1f8f3; }
.active-eyebrow { margin: 0 0 0.25rem !important; color: var(--gf-color-brand-700) !important; font-size: var(--gf-text-xs) !important; font-weight: 750; letter-spacing: 0.1em; }
.entreprise-active h2, .liste-entreprises h2 { margin: 0; color: var(--gf-color-ink); font-size: var(--gf-text-lg); }
.entreprise-active p { margin: 0.35rem 0 0; color: var(--gf-color-muted); font-size: var(--gf-text-sm); }
.liste-entreprises { display: grid; gap: 0.8rem; }
@media (max-width: 34rem) { .entreprise-active { align-items: flex-start; flex-direction: column; padding: 1rem; } }
</style>
