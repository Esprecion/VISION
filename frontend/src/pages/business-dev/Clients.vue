<script setup>
import { ref, computed } from 'vue'
import { createListResource, call } from 'frappe-ui'
import ClientFormDialog from '@/pages/business-dev/ClientFormDialog.vue'
import { useToast } from '@/composables/useToast'
import { session } from '@/data/session'
import { displayValue, formatDateTime } from '@/utils/format'
import PageHeader from '@/components/ui/PageHeader.vue'
import AppSkeleton from '@/components/ui/AppSkeleton.vue'
import AppSearchInput from '@/components/ui/AppSearchInput.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import ErrorState from '@/components/ui/ErrorState.vue'
import AppConfirmDialog from '@/components/ui/AppConfirmDialog.vue'
import DashboardRecordDetailDialog from '@/components/ui/DashboardRecordDetailDialog.vue'
import PlusIcon from '~icons/lucide/plus'
import SearchIcon from '~icons/lucide/search'

const { showToast } = useToast()
const canWrite = computed(() => session.canWrite('Client'))
const showClientDialog = ref(false)
const editName = ref(null)
const search = ref('')

const clientsResource = createListResource({
	doctype: 'Client',
	fields: [
		'name',
		'client_name',
		'first_name',
		'last_name',
		'street_barangay',
		'city_municipality',
		'province',
		'postal_code',
		'country',
		'contact_person',
		'contact_email',
		'contact_phone',
		'territory',
		'address',
		'creation',
	],
	orderBy: 'client_name asc',
	pageLength: 200,
	auto: true,
})

function onClientCreated(doc) {
	clientsResource.reload()
	showToast('Client Saved')
}

function onClientUpdated(doc) {
	clientsResource.reload()
	showToast('Client Updated')
}

function openCreate() {
	editName.value = null
	showClientDialog.value = true
}

function openEdit(client) {
	editName.value = client.name
	showClientDialog.value = true
}

const showDetail = ref(false)
const detailRecord = ref(null)

function openDetail(client) {
	detailRecord.value = { doctype: 'Client', name: client.name }
	showDetail.value = true
}

const showConfirm = ref(false)
const pendingDelete = ref(null)
const deleting = ref(false)
const deleteError = ref('')

function askDelete(client) {
	pendingDelete.value = client
	deleteError.value = ''
	showConfirm.value = true
}

async function doDelete() {
	if (!pendingDelete.value) return
	deleting.value = true
	try {
		await call('frappe.client.delete', {
			doctype: 'Client',
			name: pendingDelete.value.name,
		})
		showConfirm.value = false
		deleteError.value = ''
		clientsResource.reload()
		showToast('Client Deleted')
	} catch (e) {
		deleteError.value = String(
			e?.messages?.[0] || e?.message || 'Could not delete client.'
		).replace(/<[^>]+>/g, '')
		showConfirm.value = false
	} finally {
		deleting.value = false
		pendingDelete.value = null
	}
}

const filteredClients = computed(() => {
	const list = clientsResource.data || []
	if (!search.value.trim()) return list
	const q = search.value.toLowerCase()
	return list.filter(
		(c) =>
			(c.client_name || '').toLowerCase().includes(q) ||
			(c.first_name || '').toLowerCase().includes(q) ||
			(c.last_name || '').toLowerCase().includes(q) ||
			(c.street_barangay || '').toLowerCase().includes(q) ||
			(c.city_municipality || '').toLowerCase().includes(q) ||
			(c.province || '').toLowerCase().includes(q) ||
			(c.contact_person || '').toLowerCase().includes(q) ||
			(c.territory || '').toLowerCase().includes(q)
	)
})

function clientAddress(c) {
	const parts = [c.street_barangay, c.city_municipality, c.province, c.postal_code, c.country]
	const address = parts.filter(Boolean).join(', ')
	return address || c.address || ''
}

function clearSearch() {
	search.value = ''
}
</script>

<template>
	<div class="clients-page">
		<PageHeader title="Business Development · Clients">
			<template v-if="canWrite" #actions>
				<button class="btn-secondary" @click="openCreate">
					<PlusIcon class="btn-icon" aria-hidden="true" />
					Add Client
				</button>
			</template>
		</PageHeader>

		<AppSearchInput
			v-model="search"
			class="page-search"
			label="Search clients"
			placeholder="Search by name, contact, or territory..."
		/>

		<div v-if="deleteError" class="delete-error" role="alert">{{ deleteError }}</div>

		<div class="table-wrap">
			<AppSkeleton
				v-if="clientsResource.loading && !clientsResource.data"
				variant="table"
				:rows="6"
				:cols="6"
			/>
			<ErrorState
				v-else-if="clientsResource.error && !clientsResource.data"
				title="Couldn't load clients"
				:message="
					clientsResource.error?.messages?.[0] || clientsResource.error?.message || ''
				"
				:on-retry="() => clientsResource.reload()"
			/>
			<EmptyState
				v-else-if="!clientsResource.data?.length"
				title="No clients yet"
				:description="
					canWrite
						? 'Add your first client to start tracking contacts and territory.'
						: 'Clients will appear here once the Business Development team adds them.'
				"
			>
				<template v-if="canWrite" #action>
					<button class="btn-secondary" @click="openCreate">
						<PlusIcon class="btn-icon" aria-hidden="true" />
						Add Client
					</button>
				</template>
			</EmptyState>
			<EmptyState
				v-else-if="filteredClients.length === 0"
				:icon="SearchIcon"
				title="No matching clients"
				description="No clients match your search. Try a different name, contact, or territory."
			>
				<template #action>
					<button class="btn-secondary" @click="clearSearch">Clear search</button>
				</template>
			</EmptyState>
			<div v-else class="table-scroll">
				<table class="clients-table">
					<thead>
						<tr>
							<th>Client Name</th>
							<th>Address</th>
							<th>Contact Person</th>
							<th>Email</th>
							<th>Phone</th>
							<th>Territory</th>
							<th>Created</th>
							<th v-if="canWrite"><span class="sr-only">Actions</span></th>
						</tr>
					</thead>
					<tbody>
						<tr
							v-for="c in filteredClients"
							:key="c.name"
							class="clickable-row"
							@click="openDetail(c)"
						>
							<td class="strong">{{ c.client_name }}</td>
							<td>{{ displayValue(clientAddress(c)) }}</td>
							<td>{{ displayValue(c.contact_person) }}</td>
							<td>{{ displayValue(c.contact_email) }}</td>
							<td>{{ displayValue(c.contact_phone) }}</td>
							<td>{{ displayValue(c.territory) }}</td>
							<td>{{ formatDateTime(c.creation) }}</td>
							<td v-if="canWrite" class="actions" @click.stop>
								<button class="btn-secondary" @click="openEdit(c)">Edit</button>
								<button class="btn-secondary btn-danger" @click="askDelete(c)">
									Delete
								</button>
							</td>
						</tr>
					</tbody>
				</table>
			</div>
		</div>

		<ClientFormDialog
			v-model="showClientDialog"
			:edit-name="editName"
			@created="onClientCreated"
			@updated="onClientUpdated"
		/>
		<AppConfirmDialog
			v-model="showConfirm"
			title="Delete Client"
			:message="
				pendingDelete
					? 'Delete client ' +
					  (pendingDelete.client_name || pendingDelete.name) +
					  '? This cannot be undone.'
					: ''
			"
			confirm-label="Delete"
			destructive
			:loading="deleting"
			@confirm="doDelete"
			@cancel="pendingDelete = null"
		/>
		<DashboardRecordDetailDialog v-model="showDetail" :record="detailRecord" />
	</div>
</template>

<style scoped>
.clients-page {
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
.delete-error {
	display: flex;
	align-items: center;
	gap: var(--space-2);
	background: var(--color-red-50);
	border: 1px solid var(--color-red-200);
	color: var(--color-red-700);
	border-radius: var(--radius-md);
	padding: var(--space-2) var(--space-3);
	font-size: var(--fs-sm);
	margin-bottom: var(--space-4);
}
.btn-danger {
	color: var(--color-red-600);
}
.search-icon {
	position: absolute;
	left: var(--space-3);
	top: 50%;
	transform: translateY(-50%);
	width: 16px;
	height: 16px;
	color: var(--color-gray-500);
	pointer-events: none;
}
.search-input {
	width: 100%;
	max-width: 360px;
	border: 1px solid var(--color-gray-200);
	border-radius: var(--radius-md);
	padding: var(--space-2) var(--space-3) var(--space-2) 36px;
	font-size: var(--fs-sm);
	margin-bottom: var(--space-4);
	background: var(--color-white);
	font-family: inherit;
	color: var(--color-gray-900);
	box-sizing: border-box;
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
.clients-table {
	width: 100%;
	border-collapse: collapse;
}
.clients-table th,
.clients-table td {
	text-align: left;
	padding: var(--space-3) var(--space-4);
	font-size: var(--fs-sm);
	border-bottom: 1px solid var(--color-gray-200);
	white-space: nowrap;
}
.clients-table th {
	color: var(--color-gray-600);
	font-weight: 600;
	font-size: var(--fs-xs);
	text-transform: uppercase;
	background: var(--color-gray-50);
}
.clients-table tr:last-child td {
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
.actions {
	white-space: nowrap;
	text-align: right;
}
.actions button + button {
	margin-left: var(--space-2);
}
.sr-only {
	position: absolute;
	width: 1px;
	height: 1px;
	padding: 0;
	margin: -1px;
	overflow: hidden;
	clip: rect(0, 0, 0, 0);
	white-space: nowrap;
	border: 0;
}
@media (max-width: 640px) {
	.search-input {
		max-width: none;
	}
}
</style>
