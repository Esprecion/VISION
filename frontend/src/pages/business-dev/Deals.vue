<script setup>
import { ref, computed } from 'vue'
import { createListResource } from 'frappe-ui'
import AddDealDialog from '@/pages/business-dev/AddDealDialog.vue'
import DealDetailDialog from '@/pages/business-dev/DealDetailDialog.vue'
import { useToast } from '@/composables/useToast'
import { session } from '@/data/session'
import { displayValue, formatCurrency, formatDateTime } from '@/utils/format'
import PageHeader from '@/components/ui/PageHeader.vue'
import AppSkeleton from '@/components/ui/AppSkeleton.vue'
import AppSearchInput from '@/components/ui/AppSearchInput.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import ErrorState from '@/components/ui/ErrorState.vue'
import PlusIcon from '~icons/lucide/plus'
import SearchIcon from '~icons/lucide/search'

const { showToast } = useToast()
const canWrite = computed(() => session.canWrite('Deal'))
const search = ref('')

const dealsResource = createListResource({
	doctype: 'Deal',
	fields: ['name', 'deal_title', 'client', 'stage', 'value', 'expected_close_date', 'creation'],
	orderBy: 'modified desc',
	pageLength: 200,
	auto: true,
})

const stagesResource = createListResource({
	doctype: 'Pipeline Stage',
	fields: ['name', 'stage_name', 'sequence'],
	orderBy: 'sequence asc',
	pageLength: 100,
	auto: true,
})

const firstStage = computed(() => stagesResource.data?.[0]?.stage_name || '')

const filteredDeals = computed(() => {
	const list = dealsResource.data || []
	if (!search.value.trim()) return list
	const q = search.value.toLowerCase()
	return list.filter(
		(d) =>
			(d.deal_title || '').toLowerCase().includes(q) ||
			(d.client || '').toLowerCase().includes(q) ||
			(d.stage || '').toLowerCase().includes(q)
	)
})

function clearSearch() {
	search.value = ''
}

const showDealDialog = ref(false)
const showDealDetail = ref(false)
const selectedDealName = ref('')

function openAdd() {
	showDealDialog.value = true
}

function openDetail(deal) {
	selectedDealName.value = deal.name
	showDealDetail.value = true
}

function onCreated() {
	dealsResource.reload()
	showToast('Deal Saved')
}

function onUpdated() {
	dealsResource.reload()
}

function onDeleted() {
	dealsResource.reload()
	showToast('Deal Deleted')
}
</script>

<template>
	<div class="deals-page">
		<PageHeader title="Business Development · Deals">
			<template v-if="canWrite" #actions>
				<button class="btn-secondary" :disabled="!firstStage" @click="openAdd">
					<PlusIcon class="btn-icon" aria-hidden="true" />
					Add Deal
				</button>
			</template>
		</PageHeader>

		<AppSearchInput
			v-model="search"
			class="page-search"
			label="Search deals"
			placeholder="Search by title, client, or stage..."
		/>

		<div class="table-wrap">
			<AppSkeleton
				v-if="dealsResource.loading && !dealsResource.data"
				variant="table"
				:rows="6"
				:cols="6"
			/>
			<ErrorState
				v-else-if="dealsResource.error && !dealsResource.data"
				title="Couldn't load deals"
				:message="dealsResource.error?.messages?.[0] || dealsResource.error?.message || ''"
				:on-retry="() => dealsResource.reload()"
			/>
			<EmptyState
				v-else-if="!dealsResource.data?.length"
				title="No deals yet"
				:description="
					canWrite
						? 'Add your first deal to start tracking your sales pipeline.'
						: 'Deals will appear here once the Business Development team adds them.'
				"
			>
				<template v-if="canWrite" #action>
					<button class="btn-secondary" :disabled="!firstStage" @click="openAdd">
						<PlusIcon class="btn-icon" aria-hidden="true" />
						Add Deal
					</button>
				</template>
			</EmptyState>
			<EmptyState
				v-else-if="filteredDeals.length === 0"
				:icon="SearchIcon"
				title="No matching deals"
				description="No deals match your search. Try a different title, client, or stage."
			>
				<template #action>
					<button class="btn-secondary" @click="clearSearch">Clear search</button>
				</template>
			</EmptyState>
			<div v-else class="table-scroll">
				<table class="deals-table">
					<thead>
						<tr>
							<th>Deal Title</th>
							<th>Client</th>
							<th>Stage</th>
							<th>Value</th>
							<th>Expected Close</th>
							<th>Created</th>
						</tr>
					</thead>
					<tbody>
						<tr
							v-for="d in filteredDeals"
							:key="d.name"
							class="clickable-row"
							@click="openDetail(d)"
						>
							<td class="strong">{{ d.deal_title }}</td>
							<td>{{ displayValue(d.client) }}</td>
							<td>
								<span class="stage-badge">{{ displayValue(d.stage) }}</span>
							</td>
							<td>{{ formatCurrency(d.value) }}</td>
							<td>{{ displayValue(d.expected_close_date) }}</td>
							<td>{{ formatDateTime(d.creation) }}</td>
						</tr>
					</tbody>
				</table>
			</div>
		</div>

		<AddDealDialog v-model="showDealDialog" :stage="firstStage" @created="onCreated" />
		<DealDetailDialog
			v-model="showDealDetail"
			:deal-name="selectedDealName"
			@updated="onUpdated"
			@deleted="onDeleted"
		/>
	</div>
</template>

<style scoped>
.deals-page {
	background: var(--color-gray-50);
	min-height: 100vh;
	padding: var(--page-pad);
	color: var(--color-gray-900);
}
.btn-icon {
	width: 14px;
	height: 14px;
	flex-shrink: 0;
}
.page-search {
	max-width: 360px;
	margin-bottom: var(--space-4);
}
.table-wrap {
	background: var(--color-white);
	border: 1px solid var(--color-gray-200);
	border-radius: var(--radius-md);
	overflow: hidden;
}
.table-scroll {
	overflow-x: auto;
}
.deals-table {
	width: 100%;
	border-collapse: collapse;
}
.deals-table th,
.deals-table td {
	text-align: left;
	padding: var(--space-3) var(--space-4);
	font-size: var(--fs-sm);
	border-bottom: 1px solid var(--color-gray-200);
	white-space: nowrap;
}
.deals-table th {
	color: var(--color-gray-600);
	font-weight: 600;
	font-size: var(--fs-xs);
	text-transform: uppercase;
	background: var(--color-gray-50);
}
.deals-table tr:last-child td {
	border-bottom: none;
}
.strong {
	font-weight: 600;
}
.clickable-row {
	cursor: pointer;
}
.clickable-row:hover {
	background: var(--color-gray-50);
}
.stage-badge {
	display: inline-block;
	background: var(--color-amber-100);
	color: var(--color-amber-700);
	padding: 2px var(--space-2);
	border-radius: var(--radius-full);
	font-size: var(--fs-xs);
	font-weight: 600;
	white-space: nowrap;
}
</style>
