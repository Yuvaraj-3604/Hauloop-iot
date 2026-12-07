<template>
  <router-view v-if="$route.meta.public" />
  <AppLayout v-else>
    <Toast v-if="$route.path === '/device-onboarding'" position="top-right" />
    <router-view :key="$route.fullPath" />
  </AppLayout>
</template>

<script setup>
import Toast from 'primevue/toast';
import AppLayout from './layout/AppLayout.vue';
</script>
