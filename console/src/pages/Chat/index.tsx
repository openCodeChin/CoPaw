import {
  AgentScopeRuntimeWebUI,
  IAgentScopeRuntimeWebUIOptions,
  type IAgentScopeRuntimeWebUIInputData,
  type IAgentScopeRuntimeWebUIRef,
  type IAgentScopeRuntimeWebUISession,
} from "@agentscope-ai/chat";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Button, Modal, Result, type UploadProps } from "antd";
import {
  AudioOutlined,
  ExclamationCircleOutlined,
  PaperClipOutlined,
  SettingOutlined,
} from "@ant-design/icons";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate } from "react-router-dom";
import sessionApi from "./sessionApi";
import defaultConfig, { getDefaultConfig } from "./OptionsPanel/defaultConfig";
import Weather from "./Weather";
import { getApiToken, getApiUrl } from "../../api/config";
import { providerApi } from "../../api/modules/provider";
import ModelSelector from "./ModelSelector";
import styles from "./index.module.less";

interface CustomWindow extends Window {
  currentSessionId?: string;
  currentUserId?: string;
  currentChannel?: string;
}

declare const window: CustomWindow;

function buildModelError(): Response {
  return new Response(
    JSON.stringify({
      error: "Model not configured",
      message: "Please configure a model first",
    }),
    { status: 400, headers: { "Content-Type": "application/json" } },
  );
}

type SpeechRecognitionResultLike = {
  transcript?: string;
};

type SpeechRecognitionEventLike = {
  results?: ArrayLike<ArrayLike<SpeechRecognitionResultLike>>;
};

type SpeechRecognitionInstance = {
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  onstart: (() => void) | null;
  onend: (() => void) | null;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: unknown) => void) | null;
  start: () => void;
  stop?: () => void;
};

function useSpeechSubmit(submit: (text: string) => void) {
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const [supported, setSupported] = useState(false);
  const [recording, setRecording] = useState(false);

  useEffect(() => {
    const SpeechRecognition = (
      window as unknown as {
        SpeechRecognition?: new () => SpeechRecognitionInstance;
        webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
      }
    ).SpeechRecognition;
    const WebkitSpeechRecognition = (
      window as unknown as {
        SpeechRecognition?: new () => SpeechRecognitionInstance;
        webkitSpeechRecognition?: new () => SpeechRecognitionInstance;
      }
    ).webkitSpeechRecognition;
    const RecognitionCtor = SpeechRecognition || WebkitSpeechRecognition;
    setSupported(!!RecognitionCtor);
    if (!RecognitionCtor) return;
    const recognition = new RecognitionCtor();
    recognitionRef.current = recognition;
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => setRecording(true);
    recognition.onend = () => setRecording(false);
    recognition.onresult = (event) => {
      const transcript =
        event?.results?.[0]?.[0]?.transcript?.toString()?.trim?.() || "";
      if (transcript) submit(transcript);
    };

    return () => {
      try {
        recognition.onstart = null;
        recognition.onend = null;
        recognition.onresult = null;
        recognition.onerror = null;
        recognition.stop?.();
      } catch {
        recognitionRef.current = null;
      }
      recognitionRef.current = null;
    };
  }, [submit]);

  const toggle = useCallback(() => {
    const recognition = recognitionRef.current;
    if (!recognition) return;
    try {
      if (recording) recognition.stop?.();
      else recognition.start();
    } catch {
      setRecording(false);
    }
  }, [recording]);

  return { supported, recording, toggle };
}

type WebUISessionLike = {
  session_id?: string;
  user_id?: string;
  channel?: string;
};

type WebUIInputItemLike = {
  session?: WebUISessionLike;
};

type AgentProcessFetchArgs = {
  input: unknown[];
  biz_params?: IAgentScopeRuntimeWebUIInputData["biz_params"];
  signal?: AbortSignal;
};

type UploadRequestOption = Parameters<
  NonNullable<UploadProps["customRequest"]>
>[0];

type UploadRequestMethod = "POST" | "PUT" | "PATCH" | "post" | "put" | "patch";

type UploadRequestErrorLike = Error & {
  status?: number;
  method?: UploadRequestMethod;
  url?: string;
};

export default function ChatPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();
  const chatId = useMemo(() => {
    const match = location.pathname.match(/^\/chat\/(.+)$/);
    return match?.[1];
  }, [location.pathname]);
  const [showModelPrompt, setShowModelPrompt] = useState(false);
  const chatRef = useRef<IAgentScopeRuntimeWebUIRef | null>(null);

  const isComposingRef = useRef(false);
  const isChatActiveRef = useRef(false);
  isChatActiveRef.current =
    location.pathname === "/" || location.pathname.startsWith("/chat");

  const lastSessionIdRef = useRef<string | null>(null);
  const chatIdRef = useRef(chatId);
  const navigateRef = useRef(navigate);
  chatIdRef.current = chatId;
  navigateRef.current = navigate;

  useEffect(() => {
    const handleCompositionStart = () => {
      if (!isChatActiveRef.current) return;
      isComposingRef.current = true;
    };

    const handleCompositionEnd = () => {
      if (!isChatActiveRef.current) return;
      setTimeout(() => {
        isComposingRef.current = false;
      }, 150);
    };

    const handleKeyPress = (e: KeyboardEvent) => {
      if (!isChatActiveRef.current) return;
      const target = e.target as HTMLElement;
      if (target?.tagName === "TEXTAREA" && e.key === "Enter" && !e.shiftKey) {
        const composingFromEvent = Boolean(
          (e as KeyboardEvent & { isComposing?: boolean }).isComposing,
        );
        if (isComposingRef.current || composingFromEvent) {
          e.stopPropagation();
          e.stopImmediatePropagation();
          return false;
        }
      }
    };

    document.addEventListener("compositionstart", handleCompositionStart, true);
    document.addEventListener("compositionend", handleCompositionEnd, true);
    document.addEventListener("keypress", handleKeyPress, true);

    return () => {
      document.removeEventListener(
        "compositionstart",
        handleCompositionStart,
        true,
      );
      document.removeEventListener(
        "compositionend",
        handleCompositionEnd,
        true,
      );
      document.removeEventListener("keypress", handleKeyPress, true);
    };
  }, []);

  useEffect(() => {
    sessionApi.onSessionIdResolved = (tempId, realId) => {
      if (!isChatActiveRef.current) return;
      if (chatIdRef.current === tempId) {
        lastSessionIdRef.current = realId;
        navigateRef.current(`/chat/${realId}`, { replace: true });
      }
    };

    sessionApi.onSessionRemoved = (removedId) => {
      if (!isChatActiveRef.current) return;
      if (chatIdRef.current === removedId) {
        lastSessionIdRef.current = null;
        navigateRef.current("/chat", { replace: true });
      }
    };

    return () => {
      sessionApi.onSessionIdResolved = null;
      sessionApi.onSessionRemoved = null;
    };
  }, []);

  const getSessionListWrapped = useCallback(async () => {
    const sessions = await sessionApi.getSessionList();
    const currentChatId = chatIdRef.current;

    if (currentChatId) {
      const idx = sessions.findIndex((s) => s.id === currentChatId);
      if (idx > 0) {
        return [
          sessions[idx],
          ...sessions.slice(0, idx),
          ...sessions.slice(idx + 1),
        ];
      }
    }

    return sessions;
  }, []);

  const getSessionWrapped = useCallback(async (sessionId: string) => {
    const currentChatId = chatIdRef.current;

    if (
      isChatActiveRef.current &&
      sessionId &&
      sessionId !== lastSessionIdRef.current &&
      sessionId !== currentChatId
    ) {
      const urlId = sessionApi.getRealIdForSession(sessionId) ?? sessionId;
      lastSessionIdRef.current = urlId;
      navigateRef.current(`/chat/${urlId}`, { replace: true });
    }

    return sessionApi.getSession(sessionId);
  }, []);

  const createSessionWrapped = useCallback(
    async (session: Partial<IAgentScopeRuntimeWebUISession>) => {
      const result = await sessionApi.createSession(session);
      const newSessionId = result[0]?.id;
      if (isChatActiveRef.current && newSessionId) {
        lastSessionIdRef.current = newSessionId;
        navigateRef.current(`/chat/${newSessionId}`, { replace: true });
      }
      return result;
    },
    [],
  );

  const wrappedSessionApi = useMemo(
    () => ({
      getSessionList: getSessionListWrapped,
      getSession: getSessionWrapped,
      createSession: createSessionWrapped,
      updateSession: sessionApi.updateSession.bind(sessionApi),
      removeSession: sessionApi.removeSession.bind(sessionApi),
    }),
    [createSessionWrapped, getSessionListWrapped, getSessionWrapped],
  );

  const customFetch = useCallback(
    async (data: AgentProcessFetchArgs): Promise<Response> => {
      try {
        const activeModels = await providerApi.getActiveModels();
        if (
          !activeModels?.active_llm?.provider_id ||
          !activeModels?.active_llm?.model
        ) {
          setShowModelPrompt(true);
          return buildModelError();
        }
      } catch {
        setShowModelPrompt(true);
        return buildModelError();
      }

      const { input, biz_params } = data;
      const lastItem = input[input.length - 1] as
        | WebUIInputItemLike
        | undefined;
      const session = lastItem?.session || {};

      const requestBody = {
        input: input.slice(-1),
        session_id: window.currentSessionId || session?.session_id || "",
        user_id: window.currentUserId || session?.user_id || "default",
        channel: window.currentChannel || session?.channel || "console",
        stream: true,
        ...biz_params,
      };

      const headers: Record<string, string> = {
        "Content-Type": "application/json",
      };
      const token = getApiToken();
      if (token) headers.Authorization = `Bearer ${token}`;

      return fetch(defaultConfig?.api?.baseURL || getApiUrl("/agent/process"), {
        method: "POST",
        headers,
        body: JSON.stringify(requestBody),
        signal: data.signal,
      });
    },
    [],
  );

  const options = useMemo(() => {
    const i18nConfig = getDefaultConfig(t);

    const handleBeforeSubmit = async () => {
      if (isComposingRef.current) return false;
      return true;
    };

    const AttachTrigger: NonNullable<
      NonNullable<IAgentScopeRuntimeWebUIOptions["sender"]>["attachments"]
    >["trigger"] = ({ disabled }) => (
      <div className={styles.senderLeftActions}>
        <Button
          className={styles.iconActionButton}
          disabled={disabled}
          type="text"
          icon={<PaperClipOutlined />}
        />
        <span
          onMouseDown={(e) => {
            e.preventDefault();
            e.stopPropagation();
          }}
          onClick={(e) => {
            e.preventDefault();
            e.stopPropagation();
          }}
        >
          <VoiceSubmitButton
            disabled={disabled}
            submit={(text) => chatRef.current?.input?.submit({ query: text })}
          />
        </span>
      </div>
    );

    return {
      ...i18nConfig,
      sender: {
        ...i18nConfig.sender,
        beforeSubmit: handleBeforeSubmit,
        attachments: {
          multiple: true,
          showUploadList: false,
          trigger: AttachTrigger,
          customRequest: async (options: UploadRequestOption) => {
            const formData = new FormData();
            formData.append("file", options.file as File);
            formData.append("workspace_id", window.currentUserId || "default");

            const headers: Record<string, string> = {};
            const token = getApiToken();
            if (token) headers.Authorization = `Bearer ${token}`;

            try {
              const resp = await fetch(getApiUrl("/chat/upload"), {
                method: "POST",
                headers,
                body: formData,
              });
              if (!resp.ok) {
                throw new Error(`Upload failed: ${resp.status}`);
              }
              const data = await resp.json();
              const fileObj = options.file as File & {
                url?: string;
                response?: unknown;
                file_id?: string;
              };
              fileObj.url = data?.url;
              fileObj.file_id = data?.file_id;
              fileObj.response = data;
              options.onSuccess?.(data, options.file);
            } catch (e) {
              const err = e instanceof Error ? e : new Error("Upload failed");
              const uploadErr = err as UploadRequestErrorLike;
              uploadErr.method = "POST";
              uploadErr.url = getApiUrl("/chat/upload");
              options.onError?.(
                uploadErr as unknown as Parameters<
                  NonNullable<UploadRequestOption["onError"]>
                >[0],
              );
            }
          },
          accept:
            ".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.md,.png,.jpg,.jpeg,.gif,.webp,.mp3,.wav,.m4a,.ogg,.mp4,.avi,.mov",
        },
        afterUI: (
          <div className={styles.senderBottomRight}>
            <ModelSelector />
          </div>
        ),
      },
      session: { multiple: true, api: wrappedSessionApi },
      api: {
        ...defaultConfig.api,
        fetch: customFetch,
        cancel(data: { session_id: string }) {
          console.log(data);
        },
      },
      customToolRenderConfig: {
        "weather search mock": Weather,
      },
    } as unknown as IAgentScopeRuntimeWebUIOptions;
  }, [wrappedSessionApi, customFetch, t]);

  return (
    <div className={styles.chatRoot} style={{ height: "100%", width: "100%" }}>
      <AgentScopeRuntimeWebUI ref={chatRef} options={options} />

      <Modal open={showModelPrompt} closable={false} footer={null} width={480}>
        <Result
          icon={<ExclamationCircleOutlined style={{ color: "#faad14" }} />}
          title={t("modelConfig.promptTitle")}
          subTitle={t("modelConfig.promptMessage")}
          extra={[
            <Button key="skip" onClick={() => setShowModelPrompt(false)}>
              {t("modelConfig.skipButton")}
            </Button>,
            <Button
              key="configure"
              type="primary"
              icon={<SettingOutlined />}
              onClick={() => {
                setShowModelPrompt(false);
                navigate("/models");
              }}
            >
              {t("modelConfig.configureButton")}
            </Button>,
          ]}
        />
      </Modal>
    </div>
  );
}

function VoiceSubmitButton(props: {
  disabled?: boolean;
  submit: (text: string) => void;
}) {
  const { supported, recording, toggle } = useSpeechSubmit(props.submit);
  return (
    <Button
      className={[
        styles.iconActionButton,
        recording ? styles.iconActionButtonActive : "",
      ].join(" ")}
      disabled={!supported || props.disabled}
      type="text"
      icon={<AudioOutlined />}
      onClick={toggle}
    />
  );
}
