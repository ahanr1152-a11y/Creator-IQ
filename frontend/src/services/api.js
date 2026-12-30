import axios from 'axios';
export const api=axios.create({baseURL:import.meta.env.VITE_API_URL||'http://localhost:8000/api',timeout:12000});
export const errorText=e=>e.response?.data?.detail||e.message||'Request failed';
