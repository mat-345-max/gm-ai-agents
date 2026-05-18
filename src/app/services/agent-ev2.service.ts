import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap } from 'rxjs';
import { environment } from '../../environments/environment';
import {
  AgentChatRequest,
  AgentChatResponse,
  AgentMemorySnapshot
} from '../models/agent.models';

@Injectable({
  providedIn: 'root'
})
export class AgentEv2Service {
  private readonly baseUrl = `${environment.aiProxyUrl}/api/agent`;

  constructor(private http: HttpClient) {}

  chat(payload: AgentChatRequest): Observable<AgentChatResponse> {
    return this.http.post<AgentChatResponse>(`${this.baseUrl}/chat`, payload).pipe(
      tap({
        next: response => {
          console.group('GM AGENT EV2 RESPONSE');
          console.log('DATA:', response);
          console.groupEnd();
        },
        error: error => {
          console.group('GM AGENT EV2 ERROR');
          console.error(error);
          console.groupEnd();
        }
      })
    );
  }

  getMemory(sessionId: string): Observable<AgentMemorySnapshot> {
    return this.http.get<AgentMemorySnapshot>(`${this.baseUrl}/memory/${sessionId}`);
  }

  persistMemory(sessionId: string): Observable<{ ok: boolean; session_id: string; path: string }> {
    return this.http.post<{ ok: boolean; session_id: string; path: string }>(
      `${this.baseUrl}/memory/${sessionId}/persist`,
      {}
    );
  }
}