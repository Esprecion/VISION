<script setup>
import { ref, computed } from 'vue'
import { createListResource } from 'frappe-ui'
import ManageStagesDialog from '@/pages/business-dev/ManageStagesDialog.vue'
import DashboardRecordDetailDialog from '@/components/ui/DashboardRecordDetailDialog.vue'
import { session } from '@/data/session'
import { displayValue } from '@/utils/format'
import PageHeader from '@/components/ui/PageHeader.vue'
import AppSkeleton from '@/components/ui/AppSkeleton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import ErrorState from '@/components/ui/ErrorState.vue'
import PlusIcon from '~icons/lucide/plus'
import SettingsIcon from '~icons/lucide/settings'

const canWrite = computed(() => session.canWrite('Deal'))

const stagesResource = createListResource({
	doctype: 'Pipeline Stage',
	fields: ['name', 'stage_name', 'color', 'is_locked', 'sequence'],
	orderBy: 'sequence asc',
	pageLength: 100,
	auto: true,
})

const stages = computed(() => stagesResource.data || [])

const showManage = ref(false)
const showDetail = ref(false)
const detailRecord = ref(null)

function openManage() {
	showManage.value = true
}

function openDetail(stage) {
	detailRecord.value = { doctype: 'Pipeline Stage', name: stage.name }
	showDetail.value = true
}

function onUpdated() {
	stagesResource.reload()
}
</script>

<template>
	<div class="stages-page">
		<PageHeader title="Business Development · Stages">
			<template v-if="canWrite" #actions>
				<button class="btn-secondary" @click="openManage">
					<PlusIcon class="btn-icon" aria-hidden="true" />
					Add Stage
				</button>
			</template>
		</PageHeader>

		<div class="table-wrap">
			<AppSkeleton
				v-if="stagesResource.loading && !stagesResource.data"
				variant="table"
				:rows="4"
				:cols="4"
			/>
			<ErrorState
				v-else-if="stagesResource.error && !stagesResource.data"
				title="Couldn't load stages"
				:message="
					stagesResource.error?.messages?.[0] || stagesResource.error?.message || ''
				"
				:on-retry="() => stagesResource.reload()"
			/>
			<EmptyState
				v-else-if="!stages.length"
				title="No stages yet"
				:description="
					canWrite
						? 'Add your first pipeline stage to start organising deals.'
						: 'Stages will appear here once the Business Development team adds them.'
				"
			>
				<template v-if="canWrite" #action>
					<button class="btn-secondary" @click="openManage">
						<PlusIcon class="btn-icon" aria-hidden="true" />
						Add Stage
					</button>
				</template>
			</EmptyState>
			<div v-else class="table-scroll">
				<table class="stages-table">
					<thead>
						<tr>
							<th>Stage Name</th>
							<th>Position</th>
							<th>Status</th>
							<th v-if="canWrite"><span class="sr-only">Actions</span></th>
						</tr>
					</thead>
					<tbody>
						<tr
							v-for="stage in stages"
							:key="stage.name"
							class="clickable-row"
							@click="openDetail(stage)"
						>
							<td class="strong">
								<span
									class="dot"
									:style="{
										background: stage.color || 'var(--color-gray-400)',
									}"
								></span>
								{{ stage.stage_name }}
							</td>
							<td>{{ displayValue(stage.sequence) }}</td>
							<td>
								<span v-if="stage.is_locked" class="locked-badge">locked</span>
								<span v-else class="muted">—</span>
							</td>
							<td v-if="canWrite" class="actions" @click.stop>
								<button class="btn-secondary" @click="openManage">
									<SettingsIcon class="btn-icon" aria-hidden="true" />
									Manage
								</button>
							</td>
						</tr>
					</tbody>
				</table>
			</div>
		</div>

		<ManageStagesDialog v-model="showManage" @updated="onUpdated" />
		<DashboardRecordDetailDialog v-model="showDetail" :record="detailRecord" />
	</div>
</template>

<style scoped>
.stages-page {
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
.table-wrap {
	background: var(--color-white);
	border: 1px solid var(--color-gray-200);
	border-radius: var(--radius-md);
	overflow: hidden;
}
.table-scroll {
	overflow-x: auto;
}
.stages-table {
	width: 100%;
	border-collapse: collapse;
}
.stages-table th,
.stages-table td {
	text-align: left;
	padding: var(--space-3) var(--space-4);
	font-size: var(--fs-sm);
	border-bottom: 1px solid var(--color-gray-200);
	white-space: nowrap;
}
.stages-table th {
	color: var(--color-gray-600);
	font-weight: 600;
	font-size: var(--fs-xs);
	text-transform: uppercase;
	background: var(--color-gray-50);
}
.stages-table tr:last-child td {
	border-bottom: none;
}
.strong {
	font-weight: 600;
	display: flex;
	align-items: center;
	gap: var(--space-2);
}
.dot {
	width: 10px;
	height: 10px;
	border-radius: 50%;
	flex-shrink: 0;
}
.clickable-row {
	cursor: pointer;
}
.clickable-row:hover {
	background: var(--color-gray-50);
}
.actions {
	text-align: right;
}
.locked-badge {
	font-size: var(--fs-xs);
	color: var(--color-gray-600);
	background: var(--color-gray-100);
	padding: 2px var(--space-2);
	border-radius: var(--radius-full);
}
.muted {
	color: var(--color-gray-400);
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
</style>
