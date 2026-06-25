import { useState, useRef, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Layout,
  Typography,
  Spin,
  Input,
  Button,
  Card,
  Tag,
  Empty,
  List,
  message,
} from "antd";
import { SendOutlined, PlusOutlined } from "@ant-design/icons";
import ReactMarkdown from "react-markdown";
import { literatureApi, ragApi } from "../api/client";
import type { Message } from "../api/client";
import { useStore } from "../stores/useStore";

export default function LiteratureDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const chatEndRef = useRef<HTMLDivElement>(null);

  const { currentConversationId, setConversation } = useStore();
  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);
  const [localMessages, setLocalMessages] = useState<Message[]>([]);

  const { data: literature, isLoading } = useQuery({
    queryKey: ["literature", id],
    queryFn: () => literatureApi.get(Number(id)),
    enabled: !!id,
  });

  const { data: conversations } = useQuery({
    queryKey: ["conversations"],
    queryFn: ragApi.listConversations,
  });

  const { data: remoteMessages, refetch: refetchMessages } = useQuery({
    queryKey: ["messages", currentConversationId],
    queryFn: () => ragApi.getMessages(currentConversationId!),
    enabled: !!currentConversationId,
  });

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [localMessages, remoteMessages]);

  useEffect(() => {
    if (remoteMessages) {
      setLocalMessages(remoteMessages);
    }
  }, [remoteMessages]);

  const startNewChat = async () => {
    const conv = await ragApi.createConversation({
      literature_id: Number(id),
      title: `关于 "${literature?.title?.slice(0, 30)}" 的对话`,
    });
    setConversation(conv.id);
    setLocalMessages([]);
    return conv.id; // return ID to avoid stale-state race
  };

  const sendQuestion = async () => {
    if (!question.trim() || sending) return;
    setSending(true);

    // Use local variable to avoid stale closure over currentConversationId
    let convId = currentConversationId;
    if (!convId) {
      convId = await startNewChat();
    }

    const q = question;
    setQuestion("");

    // Optimistic user message
    setLocalMessages((prev) => [
      ...prev,
      { id: 0, conversation_id: convId!, role: "user", content: q },
    ]);

    try {
      await ragApi.query({
        conversation_id: convId!,
        question: q,
        literature_ids: id ? [Number(id)] : undefined,
      });
      refetchMessages();
    } catch {
      message.error("问答请求失败，请检查 LLM API 配置");
    }
    setSending(false);
  };

  if (isLoading) return <Spin style={{ display: "block", marginTop: 80 }} />;
  if (!literature) return <Empty description="文献不存在" />;

  return (
    <Layout style={{ height: "calc(100vh - 72px)", background: "#f5f5f5" }}>
      {/* Left: PDF/Markdown viewer */}
      <Layout.Content
        style={{
          flex: 1,
          overflow: "auto",
          padding: 16,
          background: "#fff",
          marginRight: 8,
          borderRadius: 8,
        }}
      >
        <Typography.Title level={4}>{literature.title}</Typography.Title>
        <div style={{ marginBottom: 16 }}>
          {literature.authors && (
            <Typography.Text type="secondary">{literature.authors}</Typography.Text>
          )}
          <div>
            {literature.year && <Tag color="blue">{literature.year}</Tag>}
            {literature.journal && <Tag color="green">{literature.journal}</Tag>}
            {literature.doi && <Tag>DOI: {literature.doi}</Tag>}
          </div>
        </div>
        <Card title="文献内容">
          <ReactMarkdown>
            {literature.markdown_content || literature.abstract || "暂无解析内容"}
          </ReactMarkdown>
        </Card>
      </Layout.Content>

      {/* Right: Chat panel */}
      <div
        style={{
          width: 400,
          display: "flex",
          flexDirection: "column",
          background: "#fff",
          borderRadius: 8,
          padding: 16,
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            marginBottom: 12,
          }}
        >
          <Typography.Title level={5} style={{ margin: 0 }}>
            AI 对话
          </Typography.Title>
          <Button
            icon={<PlusOutlined />}
            size="small"
            onClick={startNewChat}
          >
            新对话
          </Button>
        </div>

        {/* Messages */}
        <div style={{ flex: 1, overflow: "auto", marginBottom: 12 }}>
          {!currentConversationId ? (
            <Empty description="开始新对话提问" />
          ) : localMessages.length === 0 ? (
            <Empty description="输入问题开始对话" />
          ) : (
            <List
              dataSource={localMessages}
              renderItem={(msg: Message) => (
                <div
                  style={{
                    marginBottom: 12,
                    padding: 8,
                    borderRadius: 8,
                    background:
                      msg.role === "user" ? "#e6f4ff" : "#f6ffed",
                    textAlign: msg.role === "user" ? "right" : "left",
                  }}
                >
                  <Typography.Text>{msg.content}</Typography.Text>
                </div>
              )}
            />
          )}
          <div ref={chatEndRef} />
        </div>

        {/* Input */}
        <Input.TextArea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="输入你的问题，按 Enter 发送..."
          rows={3}
          onPressEnter={(e) => {
            if (!e.shiftKey) {
              e.preventDefault();
              sendQuestion();
            }
          }}
          disabled={sending}
        />
      </div>
    </Layout>
  );
}
