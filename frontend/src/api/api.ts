import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const api = {
  checkHealth: async () => {
    const response = await apiClient.get('/health/');
    return response.data;
  },

  /** Original three-file upload — preserved for backward compatibility. */
  uploadDatasets: async (trialSummary: File, sitePerformance: File, patientData: File) => {
    const formData = new FormData();
    formData.append("trial_summary", trialSummary);
    formData.append("site_performance", sitePerformance);
    formData.append("patient_data", patientData);

    const response = await apiClient.post('/data/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  /**
   * Generic multi-file upload. Accepts any number of CSV / XLSX / XLS files
   * with any filename. The server automatically classifies and routes each file.
   */
  uploadGeneric: async (files: File[]) => {
    const formData = new FormData();
    files.forEach(file => formData.append('files', file));

    const response = await apiClient.post('/data/upload-generic', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  getDashboardOverview: async () => {
    const response = await apiClient.get('/dashboard/overview');
    return response.data;
  }
};
