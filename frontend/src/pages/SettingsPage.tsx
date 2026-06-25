import { useState, useEffect } from "react";
import { Card, Form, Input, Button, message, Spin, Typography } from "antd";
import { SaveOutlined, KeyOutlined } from "@ant-design/icons";
import client from "../api/client";

export default function SettingsPage() {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadConfig();
  }, []);

  const loadConfig = async () => {
    try {
      const { data } = await client.get("/settings/config");
      form.setFieldsValue(data);
    } catch {
      message.error("加载配置失败");
    }
    setLoading(false);
  };

  const handleSave = async (values: Record<string, string>) => {
    setSaving(true);
    try {
      await client.put("/settings/config", values);
      message.success("配置已保存");
    } catch {
      message.error("保存失败");
    }
    setSaving(false);
  };

  if (loading) return <Spin style={{ display: "block", marginTop: 80 }} />;

  return (
    <div style={{ maxWidth: 560, margin: "0 auto" }}>
      <Typography.Title level={4}>
        <KeyOutlined /> API 配置
      </Typography.Title>
      <Card>
        <Form form={form} layout="vertical" onFinish={handleSave}>
          <Form.Item
            label="API 地址"
            name="llm_api_base"
            rules={[{ required: true, message: "请输入 API 地址" }]}
          >
            <Input placeholder="https://api.deepseek.com/v1" />
          </Form.Item>

          <Form.Item
            label="API Key"
            name="llm_api_key"
            rules={[{ required: true, message: "请输入 API Key" }]}
          >
            <Input.Password
              placeholder="sk-..."
              visibilityToggle
            />
          </Form.Item>

          <Form.Item
            label="模型名称"
            name="llm_model"
            rules={[{ required: true, message: "请输入模型名称" }]}
          >
            <Input placeholder="deepseek-chat" />
          </Form.Item>

          <Form.Item
            label="Embedding 模型"
            name="embedding_model"
            tooltip="本地 HuggingFace 模型，首次使用会自动下载"
          >
            <Input placeholder="BAAI/bge-small-zh-v1.5" />
          </Form.Item>

          <Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              icon={<SaveOutlined />}
              loading={saving}
              block
            >
              保存配置
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
}
