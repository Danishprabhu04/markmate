const API_BASE_URL = 'http://localhost:8000/api/v1';

class ApiService {
  private token: string | null = null;

  setToken(token: string) {
    this.token = token;
  }

  private async fetch(endpoint: string, options: RequestInit = {}): Promise<Response> {
    const url = `${API_BASE_URL}${endpoint}`;
    const headers: Record<string, string> = {
      ...options.headers as Record<string, string>,
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    // For FormData, don't set Content-Type
    if (!(options.body instanceof FormData)) {
      headers['Content-Type'] = headers['Content-Type'] || 'application/json';
    }

    const response = await fetch(url, {
      ...options,
      headers,
    });

    if (!response.ok) {
      throw new Error(`API error: ${response.status} ${response.statusText}`);
    }

    return response;
  }

  // Auth endpoints
  async register(data: { username: string; email: string; password: string; role: string }) {
    const response = await fetch(`${API_BASE_URL}/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!response.ok) throw new Error('Registration failed');
    const result = await response.json();
    this.setToken(result.access_token);
    return result;
  }

  async login(data: { username: string; password: string }) {
    const response = await fetch(`${API_BASE_URL}/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!response.ok) throw new Error('Login failed');
    const result = await response.json();
    this.setToken(result.access_token);
    return result;
  }

  // Exam endpoints
  async uploadAnswerKey(file: File, title?: string, subject?: string) {
    const formData = new FormData();
    formData.append('file', file);
    if (title) formData.append('title', title);
    if (subject) formData.append('subject', subject);

    const response = await this.fetch('/answer-key/upload', {
      method: 'POST',
      body: formData,
      headers: this.token ? { 'Authorization': `Bearer ${this.token}` } : {},
    });

    return response.json();
  }

  async uploadAnswerScript(file: File, answerKeyId: string, studentId?: string, studentName?: string) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('answer_key_id', answerKeyId);
    if (studentId) formData.append('student_id', studentId);
    if (studentName) formData.append('student_name', studentName);

    const response = await this.fetch('/answer-script/upload', {
      method: 'POST',
      body: formData,
      headers: this.token ? { 'Authorization': `Bearer ${this.token}` } : {},
    });

    return response.json();
  }

  async processAnswerScript(scriptId: string) {
    const response = await this.fetch(`/answer-script/process/${scriptId}`, {
      method: 'POST',
    });
    return response.json();
  }

  async getAnswerScriptResults(scriptId: string) {
    const response = await this.fetch(`/answer-script/${scriptId}/results`);
    return response.json();
  }

  async overrideScore(scriptId: string, questionNumber: number, score: number, feedback?: string) {
    const response = await this.fetch(`/override/${scriptId}/question/${questionNumber}`, {
      method: 'PUT',
      body: JSON.stringify({ score, feedback }),
    });
    return response.json();
  }
}

export const apiService = new ApiService();
