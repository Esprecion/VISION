<template>
	<main class="login">
		<section class="login-card" aria-labelledby="login-title">
			<div class="login-brand">VISION</div>
			<h1 id="login-title" class="login-title">Log in</h1>
			<p class="login-sub">Sign in to access your modules.</p>

			<form class="login-form" novalidate @submit.prevent="submit">
				<AppTextInput
					v-model="account"
					label="Account name"
					type="text"
					placeholder="Account name"
					autocomplete="username"
					:error="accountError"
				/>
				<AppTextInput
					v-model="password"
					label="Password"
					type="password"
					placeholder="Password"
					autocomplete="current-password"
					:error="passwordError"
				/>

				<div v-if="errorText" class="login-error" role="alert">
					<AlertCircleIcon aria-hidden="true" />
					<span>{{ errorText }}</span>
				</div>

				<AppButton
					type="submit"
					theme="gray"
					variant="solid"
					size="md"
					class="login-submit"
					:loading="session.login.loading"
				>
					Log in
				</AppButton>
			</form>
		</section>
	</main>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import AppTextInput from '@/components/ui/AppTextInput.vue'
import AppButton from '@/components/ui/AppButton.vue'
import { session, setPostLoginRedirect } from '@/data/session'
import AlertCircleIcon from '~icons/lucide/alert-circle'

const route = useRoute()
const account = ref('')
const password = ref('')
const attempted = ref(false)
const invalid = ref(false)

const missing = computed(() => !account.value.trim() || !password.value)
const accountBlank = computed(() => !account.value.trim())
const passwordBlank = computed(() => !password.value)

const accountError = computed(() => (attempted.value && accountBlank.value ? 'Required' : ''))
const passwordError = computed(() => (attempted.value && passwordBlank.value ? 'Required' : ''))

const errorText = computed(() => {
	if (attempted.value && missing.value) {
		return 'Please enter your account name and password.'
	}
	if (invalid.value) return 'Invalid account name or password.'
	return ''
})

watch(
	() => session.login.error,
	(error) => {
		if (error) invalid.value = true
	}
)

watch([account, password], () => {
	if (invalid.value) invalid.value = false
})

function submit() {
	attempted.value = true
	invalid.value = false
	session.login.reset()
	if (missing.value) return
	setPostLoginRedirect(String(route.query.redirect || ''))
	session.login.submit({ usr: account.value.trim(), pwd: password.value }).catch(() => {})
}
</script>

<style scoped>
.login {
	min-height: 100vh;
	display: flex;
	align-items: center;
	justify-content: center;
	padding: var(--page-pad);
	background: radial-gradient(circle at top right, var(--brand-100), transparent 45%),
		var(--color-gray-50);
	color: var(--color-gray-900);
}
.login-card {
	width: min(400px, 100%);
	background: var(--color-white);
	border: 1px solid var(--color-gray-200);
	border-radius: var(--radius-lg);
	box-shadow: var(--shadow-md);
	padding: var(--space-8);
}
.login-brand {
	color: var(--brand-500);
	font-weight: 700;
	font-size: var(--fs-lg);
	letter-spacing: 0.04em;
	margin-bottom: var(--space-5);
}
.login-title {
	margin: 0;
	font-size: var(--fs-xl);
	font-weight: 700;
}
.login-sub {
	margin: var(--space-1) 0 var(--space-6);
	color: var(--color-gray-600);
	font-size: var(--fs-sm);
}
.login-form {
	display: flex;
	flex-direction: column;
	gap: var(--space-4);
}
.login-error {
	display: flex;
	align-items: flex-start;
	gap: var(--space-2);
	background: var(--color-red-100);
	border: 1px solid var(--color-red-200);
	color: var(--color-red-700);
	border-radius: var(--radius-md);
	padding: var(--space-3);
	font-size: var(--fs-sm);
}
.login-error svg {
	width: 16px;
	height: 16px;
	flex: none;
	margin-top: 2px;
}
.login-submit {
	width: 100%;
	margin-top: var(--space-1);
}
</style>
