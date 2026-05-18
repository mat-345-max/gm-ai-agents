import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { FaqResponse } from '../models/faq.models';
import {
  ProductSuggestion,
  RecommendationResponse,
  RecommendationState,
  RecommendationStep
} from '../models/recommendation.models';
import {
  AgentChatResponse,
  AgentMemorySnapshot,
  AgentPlanStep,
  AgentToolExecution,
  AgentTrace
} from '../models/agent.models';
import { CatalogContextService } from '../services/catalog-context.service';
import { FaqService } from '../services/faq.service';
import { RecommendationService } from '../services/recommendation.service';
import { AgentEv2Service } from '../services/agent-ev2.service';

type HubTab = 'faq' | 'recommendation' | 'agents-ev2';
type ChatMessageRole = 'assistant' | 'user';
type Ev2Mode = 'faq' | 'recommendation';
type Ev2RecommendationStep = 'need' | 'budget' | 'brand' | 'use' | 'priority' | 'done';

interface ChatMessage {
  role: ChatMessageRole;
  text: string;
}

interface Ev2Product {
  id?: number | string;
  nombre: string;
  descripcion?: string;
  categoria?: string;
  marca?: string;
  precio?: number | string;
  stock?: number | string;
  image?: string;
  specs?: string[];
  recommendationNote?: string;
  rankLabel?: string;
}

interface Ev2ModeState {
  draft: string;
  loading: boolean;
  sessionId: string;
  lastTrace: AgentTrace | null;
  lastPlan: AgentPlanStep[];
  lastMemory: AgentMemorySnapshot | null;
  answer: string;
  faqSuggestions: string[];
  faqFeaturedProduct: Ev2Product | null;
  faqRelatedProducts: Ev2Product[];
  recommendationProducts: Ev2Product[];
  activeProductIndex: number;
  budgetInput: string;
  budget?: number;
  budgetError: string;
  recommendationStep: Ev2RecommendationStep;
  recommendationNeed: string;
  recommendationBrand: string;
  recommendationUse: string;
  recommendationPriority: string;
}

const initialAssistantMessage =
  'Cuentame que componente buscas y agrega tu presupuesto en CLP. Sin presupuesto no puedo avanzar a la recomendacion.';

const budgetPromptMessage = 'Necesito tu presupuesto en CLP para continuar con la recomendacion.';

const rankDescriptions = [
  'Este es el mejor componente que te recomiendo.',
  'Este es el segundo componente que te recomiendo como alternativa fuerte.',
  'Este es el tercer componente que te recomiendo por si quieres otra opcion potente.',
  'Este es el cuarto componente que te recomiendo para comparar.',
  'Este es el quinto componente que te recomiendo como respaldo.'
];

const placeholderByStep: Record<RecommendationStep, string> = {
  initial: 'Ejemplo: quiero una grafica para jugar en 4k con 600000',
  category: 'Escribe el componente que buscas',
  brand: 'Escribe una marca o responde sin preferencia',
  use: 'Ejemplo: gaming, oficina, edicion, diseno grafico o general',
  priority: 'Elige: calidad, precio o calidad/precio',
  done: 'Describe una nueva necesidad para otra recomendacion'
};

const stepButtonLabel: Record<RecommendationStep, string> = {
  initial: 'Comenzar recomendacion',
  category: 'Confirmar componente',
  brand: 'Confirmar marca',
  use: 'Confirmar uso',
  priority: 'Generar recomendacion',
  done: 'Nueva consulta'
};

const parseBudgetValue = (value: string) => {
  const digits = String(value || '').replace(/\D/g, '');
  return digits ? Number.parseInt(digits, 10) : undefined;
};

const formatBudgetInput = (value: string) => {
  const parsedBudget = parseBudgetValue(value);
  return parsedBudget ? `$${parsedBudget.toLocaleString('es-CL')}` : '';
};

const formatBudgetDisplay = (budget?: number) =>
  budget ? `$${budget.toLocaleString('es-CL')}` : 'Presupuesto obligatorio';

const slideCopy = (product: ProductSuggestion, index: number) => ({
  title: product.rankLabel || `Recomendacion ${index + 1}`,
  subtitle: rankDescriptions[index] || `Esta es la recomendacion ${index + 1}.`,
  body: product.recommendationNote || 'Te la muestro como una opcion valida segun tu consulta.'
});

const ev2SlideCopy = (product: Ev2Product, index: number) => ({
  title: product.rankLabel || `Recomendacion ${index + 1}`,
  subtitle: rankDescriptions[index] || `Esta es la recomendacion ${index + 1}.`,
  body: product.recommendationNote || product.descripcion || 'Opcion encontrada segun tu consulta.'
});

@Component({
  selector: 'app-ia-hub',
  templateUrl: './ia-hub.page.html',
  styleUrls: ['./ia-hub.page.scss']
})
export class IaHubPage implements OnInit {
  activeTab: HubTab = 'faq';

  faqForm!: FormGroup;
  faqResult: FaqResponse | null = null;
  loadingFaq = false;

  recommendationMessages: ChatMessage[] = [{ role: 'assistant', text: initialAssistantMessage }];
  recommendationDraft = '';
  recommendationBudget = '';
  budgetError = '';
  loadingRecommendation = false;
  currentStep: RecommendationStep = 'initial';
  conversationState: RecommendationState = { baseRequest: '' };
  quickOptions: string[] = [];
  suggestions: ProductSuggestion[] = [];
  activeSuggestionIndex = 0;

  ev2Mode: Ev2Mode = 'faq';
  ev2Debug = true;

  ev2StateByMode: Record<Ev2Mode, Ev2ModeState> = {
    faq: this.createEv2ModeState('faq'),
    recommendation: this.createEv2ModeState('recommendation')
  };

  constructor(
    private fb: FormBuilder,
    private catalogContextService: CatalogContextService,
    private faqService: FaqService,
    private recommendationService: RecommendationService,
    private agentEv2Service: AgentEv2Service
  ) {}

  ngOnInit(): void {
    this.faqForm = this.fb.group({
      pregunta: ['', Validators.required]
    });

    this.catalogContextService.getCatalog().subscribe({
      next: () => undefined,
      error: error => console.error('Error cargando catalogo para FAQ fallback:', error)
    });
  }

  changeTab(tab: HubTab): void {
    this.activeTab = tab;
  }

  get activeProduct(): ProductSuggestion | null {
    return this.suggestions[this.activeSuggestionIndex] || null;
  }

  get activeSlide() {
    return this.activeProduct ? slideCopy(this.activeProduct, this.activeSuggestionIndex) : null;
  }

  get recommendationSummaryChips(): string[] {
    const chips = [formatBudgetDisplay(this.conversationState.budget)];

    if (this.conversationState.category) chips.push(this.conversationState.category);
    if (this.conversationState.preferredBrand && !this.conversationState.anyBrand) chips.push(this.conversationState.preferredBrand);
    if (this.conversationState.anyBrand) chips.push('Marcas generales');
    if (this.conversationState.useCase) chips.push(this.conversationState.useCase);
    if (this.conversationState.priority) chips.push(this.conversationState.priority);

    return chips;
  }

  get recommendationPlaceholder(): string {
    return placeholderByStep[this.currentStep];
  }

  get recommendationButtonLabel(): string {
    return stepButtonLabel[this.currentStep];
  }

  get recommendationBudgetDisplay(): string {
    return formatBudgetDisplay(this.conversationState.budget);
  }

  get ev2State(): Ev2ModeState {
    return this.ev2StateByMode[this.ev2Mode];
  }

  get ev2Draft(): string {
    return this.ev2State.draft;
  }

  set ev2Draft(value: string) {
    this.ev2State.draft = value;
  }

  get ev2Loading(): boolean {
    return this.ev2State.loading;
  }

  get ev2LastTrace(): AgentTrace | null {
    return this.ev2State.lastTrace;
  }

  get ev2LastPlan(): AgentPlanStep[] {
    return this.ev2State.lastPlan;
  }

  get ev2LastMemory(): AgentMemorySnapshot | null {
    return this.ev2State.lastMemory;
  }

  get ev2ActiveRecommendationProduct(): Ev2Product | null {
    return this.ev2State.recommendationProducts[this.ev2State.activeProductIndex] || null;
  }

  get ev2ActiveRecommendationSlide() {
    return this.ev2ActiveRecommendationProduct
      ? ev2SlideCopy(this.ev2ActiveRecommendationProduct, this.ev2State.activeProductIndex)
      : null;
  }

  get ev2Metadata(): Record<string, unknown> {
    if (this.ev2Mode === 'faq') {
      return {
        force_intent: 'faq',
        user_name: this.usuario.nombre,
        user_email: this.usuario.correo
      };
    }

    return {
      force_intent: 'recommendation',
      budget: this.ev2State.budget
    };
  }

  get ev2Placeholder(): string {
    if (this.ev2Mode === 'faq') return 'Ejemplo: que vende GM-COMPONENTS';

    if (this.ev2State.recommendationStep === 'need') {
      return 'Ejemplo: necesito una tarjeta grafica para gaming';
    }

    if (this.ev2State.recommendationStep === 'brand') {
      return 'Ejemplo: Nvidia, AMD o sin preferencia';
    }

    if (this.ev2State.recommendationStep === 'use') {
      return 'Ejemplo: gaming, oficina, edicion, diseno grafico o general';
    }

    if (this.ev2State.recommendationStep === 'priority') {
      return 'Ejemplo: calidad, precio o calidad/precio';
    }

    return 'Ingresa los datos solicitados';
  }

  get ev2ButtonLabel(): string {
    if (this.ev2Loading) return 'Consultando...';
    if (this.ev2Mode === 'faq') return 'Consultar FAQ Agent';
    if (this.ev2State.recommendationStep === 'done') return 'Nueva recomendacion';
    return 'Continuar';
  }

  onBudgetInput(event: Event): void {
    const input = event.target as HTMLInputElement;
    this.recommendationBudget = formatBudgetInput(input?.value || '');

    if (parseBudgetValue(this.recommendationBudget)) {
      this.budgetError = '';
    }
  }

  onEv2BudgetInput(event: Event): void {
    const input = event.target as HTMLInputElement;
    const formatted = formatBudgetInput(input?.value || '');
    const parsed = parseBudgetValue(formatted);

    this.ev2State.budgetInput = formatted;
    this.ev2State.budget = parsed;
    this.ev2State.budgetError = parsed ? '' : this.ev2State.budgetError;
  }

  selectEv2Mode(mode: Ev2Mode): void {
    this.ev2Mode = mode;
  }

  resetFaq(): void {
    this.faqForm.reset({ pregunta: '' });
    this.faqResult = null;
  }

  resetRecommendationConversation(): void {
    this.recommendationMessages = [{ role: 'assistant', text: initialAssistantMessage }];
    this.recommendationDraft = '';
    this.recommendationBudget = '';
    this.budgetError = '';
    this.currentStep = 'initial';
    this.conversationState = { baseRequest: '' };
    this.quickOptions = [];
    this.suggestions = [];
    this.activeSuggestionIndex = 0;
  }

  resetEv2Conversation(): void {
    this.ev2StateByMode[this.ev2Mode] = this.createEv2ModeState(this.ev2Mode, true);
  }

  submitFaq(): void {
    if (this.faqForm.invalid) {
      this.faqForm.markAllAsTouched();
      return;
    }

    this.loadingFaq = true;
    this.faqResult = null;

    this.faqService.askFaq({
      mode: 'faq',
      usuario: this.usuario,
      pregunta: this.faqForm.value.pregunta,
      productos: []
    }).subscribe({
      next: response => {
        this.faqResult = response;
        this.loadingFaq = false;
      },
      error: error => {
        console.error(error);
        this.loadingFaq = false;
        alert('No fue posible responder la consulta FAQ.');
      }
    });
  }

  submitRecommendationForm(): void {
    if (this.currentStep === 'done') {
      this.resetRecommendationConversation();
      return;
    }

    void this.submitRecommendationMessage(this.recommendationDraft);
  }

  submitRecommendationQuickOption(option: string): void {
    void this.submitRecommendationMessage(option);
  }

  submitEv2(): void {
    if (this.ev2Mode === 'faq') {
      this.submitEv2Faq();
      return;
    }

    this.submitEv2Recommendation();
  }

  persistEv2Memory(): void {
    this.agentEv2Service.persistMemory(this.ev2State.sessionId).subscribe({
      next: response => console.log('GM AGENT EV2 MEMORY PERSISTED =>', response),
      error: error => console.error('No fue posible persistir la memoria EV2:', error)
    });
  }

  previousSuggestion(): void {
    if (this.suggestions.length <= 1) return;
    this.activeSuggestionIndex =
      this.activeSuggestionIndex === 0 ? this.suggestions.length - 1 : this.activeSuggestionIndex - 1;
  }

  nextSuggestion(): void {
    if (this.suggestions.length <= 1) return;
    this.activeSuggestionIndex =
      this.activeSuggestionIndex === this.suggestions.length - 1 ? 0 : this.activeSuggestionIndex + 1;
  }

  selectSuggestion(index: number): void {
    this.activeSuggestionIndex = index;
  }

  previousEv2Product(): void {
    const items = this.ev2State.recommendationProducts;
    if (items.length <= 1) return;

    this.ev2State.activeProductIndex =
      this.ev2State.activeProductIndex === 0 ? items.length - 1 : this.ev2State.activeProductIndex - 1;
  }

  nextEv2Product(): void {
    const items = this.ev2State.recommendationProducts;
    if (items.length <= 1) return;

    this.ev2State.activeProductIndex =
      this.ev2State.activeProductIndex === items.length - 1 ? 0 : this.ev2State.activeProductIndex + 1;
  }

  selectEv2Product(index: number): void {
    this.ev2State.activeProductIndex = index;
  }

  private submitEv2Faq(): void {
    const state = this.ev2State;
    const text = state.draft.trim();

    if (!text || state.loading) return;

    state.loading = true;
    state.answer = '';

    this.agentEv2Service.chat({
      session_id: state.sessionId,
      user_message: text,
      debug: this.ev2Debug,
      metadata: this.ev2Metadata
    }).subscribe({
      next: response => {
        state.lastTrace = response.trace;
        state.lastPlan = response.plan || [];
        state.lastMemory = response.memory || null;
        state.draft = '';
        state.loading = false;
        this.applyEv2StructuredOutput(response);
      },
      error: error => {
        console.error(error);
        state.answer = 'No fue posible consultar con FAQ Agent.';
        state.loading = false;
      }
    });
  }

  private submitEv2Recommendation(): void {
    const state = this.ev2State;
    const text = state.draft.trim();

    if (state.loading) return;

    if (state.recommendationStep === 'done') {
      this.resetEv2Conversation();
      return;
    }

    if (state.recommendationStep === 'need') {
      if (!text) return;

      state.recommendationNeed = text;
      state.answer = 'Perfecto. Ahora dime tu presupuesto en CLP.';
      state.draft = '';
      state.recommendationStep = 'budget';
      return;
    }

    if (state.recommendationStep === 'budget') {
      if (!state.budget || state.budget <= 0) {
        state.budgetError = 'Ingresa tu presupuesto en CLP para continuar.';
        state.answer = 'Necesito tu presupuesto en CLP antes de seguir.';
        return;
      }

      state.answer = 'Bien. Ahora dime si prefieres alguna marca.';
      state.draft = '';
      state.recommendationStep = 'brand';
      return;
    }

    if (state.recommendationStep === 'brand') {
      state.recommendationBrand = text || 'sin preferencia';
      state.answer = 'Perfecto. Ahora dime el uso principal.';
      state.draft = '';
      state.recommendationStep = 'use';
      return;
    }

    if (state.recommendationStep === 'use') {
      if (!text) return;

      state.recommendationUse = text;
      state.answer = 'Entendido. Por ultimo, dime tu prioridad: calidad, precio o calidad/precio.';
      state.draft = '';
      state.recommendationStep = 'priority';
      return;
    }

    if (state.recommendationStep === 'priority') {
      if (!text) return;

      state.recommendationPriority = text;
      state.draft = '';
      this.runEv2Recommendation();
    }
  }

  private runEv2Recommendation(): void {
    const state = this.ev2State;

    const message = [
      state.recommendationNeed,
      `Presupuesto CLP: ${state.budget}`,
      `Marca preferida: ${state.recommendationBrand || 'sin preferencia'}`,
      `Uso principal: ${state.recommendationUse || 'general'}`,
      `Prioridad: ${state.recommendationPriority || 'calidad/precio'}`
    ].join('. ');

    state.loading = true;
    state.budgetError = '';
    state.answer = '';
    state.recommendationProducts = [];
    state.activeProductIndex = 0;

    this.agentEv2Service.chat({
      session_id: state.sessionId,
      user_message: message,
      debug: this.ev2Debug,
      metadata: this.ev2Metadata
    }).subscribe({
      next: response => {
        state.lastTrace = response.trace;
        state.lastPlan = response.plan || [];
        state.lastMemory = response.memory || null;
        state.loading = false;
        state.recommendationStep = 'done';
        this.applyEv2StructuredOutput(response);
      },
      error: error => {
        console.error(error);
        state.answer = 'No fue posible consultar con Recommendation Agent.';
        state.loading = false;
      }
    });
  }

  private async submitRecommendationMessage(rawText: string): Promise<void> {
    const text = String(rawText || '').trim();
    if (!text) return;

    const resolvedBudget = this.conversationState.budget ?? parseBudgetValue(this.recommendationBudget);

    if (this.currentStep === 'initial' && (!resolvedBudget || resolvedBudget <= 0)) {
      this.budgetError = 'Debes ingresar tu presupuesto en CLP para continuar.';

      const lastMessage = this.recommendationMessages[this.recommendationMessages.length - 1];
      if (!lastMessage || lastMessage.text !== budgetPromptMessage) {
        this.recommendationMessages = [...this.recommendationMessages, { role: 'assistant', text: budgetPromptMessage }];
      }
      return;
    }

    this.loadingRecommendation = true;
    this.budgetError = '';
    this.recommendationMessages = [...this.recommendationMessages, { role: 'user', text }];

    this.recommendationService.getRecommendation({
      message: text,
      budget: resolvedBudget,
      step: this.currentStep,
      state: this.currentStep === 'initial' ? undefined : this.conversationState
    }).subscribe({
      next: (response: RecommendationResponse) => {
        this.recommendationMessages = [
          ...this.recommendationMessages,
          { role: 'assistant', text: response.answer || 'No pude responder en este intento.' }
        ];

        this.conversationState = response.state;
        this.currentStep = response.nextStep || 'done';
        this.quickOptions = response.quickOptions || [];
        this.suggestions = response.mode === 'result' ? response.suggestions || [] : [];
        this.activeSuggestionIndex = 0;
        this.recommendationDraft = '';
        this.loadingRecommendation = false;
      },
      error: error => {
        console.error(error);
        this.loadingRecommendation = false;
        alert('No fue posible generar la recomendacion.');
      }
    });
  }

  private applyEv2StructuredOutput(response: AgentChatResponse): void {
    const state = this.ev2State;
    const toolData = this.extractPrimaryToolOutput(response.tools_used || []);

    state.answer = String(toolData?.answer || toolData?.respuesta || response.answer || '');
    state.faqSuggestions = [];
    state.faqFeaturedProduct = null;
    state.faqRelatedProducts = [];
    state.recommendationProducts = [];
    state.activeProductIndex = 0;

    if (this.ev2Mode === 'faq') {
      state.faqSuggestions = this.asStringArray(toolData?.suggestions || toolData?.sugerencias);
      state.faqFeaturedProduct = this.asProduct(toolData?.featured_product || toolData?.productoDestacado);
      state.faqRelatedProducts = this.asProductArray(toolData?.related_products || toolData?.productosRelacionados);
      return;
    }

    state.recommendationProducts = this.filterProductsByBudget(
      this.asProductArray(toolData?.suggestions || []),
      state.budget
    );

    if (!state.recommendationProducts.length && state.answer) {
      state.answer = `${state.answer}\n\nNo encontre productos con imagen dentro de ese presupuesto.`;
    }
  }

  private filterProductsByBudget(products: Ev2Product[], budget?: number): Ev2Product[] {
    if (!budget) return products;

    return products.filter(product => {
      const price = Number(String(product.precio || '').replace(/\D/g, ''));
      return !price || price <= budget;
    });
  }

  private extractPrimaryToolOutput(tools: AgentToolExecution[]): Record<string, unknown> {
    const selected =
      tools.find(tool => tool.tool_name === 'recommendation_lookup') ||
      tools.find(tool => tool.tool_name === 'faq_lookup') ||
      tools[0];

    if (!selected?.tool_output) {
      return {};
    }

    try {
      return JSON.parse(selected.tool_output) as Record<string, unknown>;
    } catch {
      return {};
    }
  }

  private asStringArray(value: unknown): string[] {
    return Array.isArray(value)
      ? value.map(item => String(item || '').trim()).filter(Boolean)
      : [];
  }

  private asProduct(value: unknown): Ev2Product | null {
    if (!value || typeof value !== 'object') {
      return null;
    }

    return value as Ev2Product;
  }

  private asProductArray(value: unknown): Ev2Product[] {
    if (!Array.isArray(value)) {
      return [];
    }

    return value.filter(item => item && typeof item === 'object') as Ev2Product[];
  }

  private createEv2ModeState(mode: Ev2Mode, forceNew = false): Ev2ModeState {
    const sessionId = this.createEv2SessionId(mode, forceNew);

    return {
      sessionId,
      draft: '',
      loading: false,
      lastTrace: null,
      lastPlan: [],
      lastMemory: null,
      answer: mode === 'faq'
        ? ''
        : 'Recommendation Agent listo. Primero dime que componente necesitas.',
      faqSuggestions: [],
      faqFeaturedProduct: null,
      faqRelatedProducts: [],
      recommendationProducts: [],
      activeProductIndex: 0,
      budgetInput: '',
      budget: undefined,
      budgetError: '',
      recommendationStep: 'need',
      recommendationNeed: '',
      recommendationBrand: '',
      recommendationUse: '',
      recommendationPriority: ''
    };
  }

  private createEv2SessionId(mode: Ev2Mode, forceNew = false): string {
    const key = `gm_ev2_${mode}_session_id`;
    const current = sessionStorage.getItem(key);

    if (current && !forceNew) {
      return current;
    }

    const value = `ev2-${mode}-${Math.random().toString(36).slice(2, 10)}`;
    sessionStorage.setItem(key, value);
    return value;
  }

  private get usuario() {
    return {
      correo: sessionStorage.getItem('correo') || 'demo@gmcomponents.cl',
      nombre: sessionStorage.getItem('nombre') || 'Usuario Demo',
      rol: 'cliente' as const
    };
  }
}