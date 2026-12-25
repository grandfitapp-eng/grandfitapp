import { mount } from 'svelte';
import './styles/app.css';
import App from './App.svelte';
import { watchAppUpdates } from './lib/utils/appUpdate';

const target = document.getElementById('app');
if (target) {
  watchAppUpdates();
  mount(App, { target });
}
