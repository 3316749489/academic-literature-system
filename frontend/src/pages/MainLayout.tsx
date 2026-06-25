import { useState } from "react";
import { Outlet, useNavigate, useLocation } from "react-router-dom";
import { Layout, Menu, Upload, Button, message } from "antd";
import { FileTextOutlined, UploadOutlined, SettingOutlined } from "@ant-design/icons";
import { useQueryClient } from "@tanstack/react-query";
import { literatureApi } from "../api/client";

const { Sider, Content } = Layout;

export default function MainLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        style={{ background: "#fff" }}
      >
        <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
          <div
            style={{
              height: 48,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontWeight: 700,
              fontSize: collapsed ? 14 : 16,
              borderBottom: "1px solid #f0f0f0",
              flexShrink: 0,
            }}
          >
            {collapsed ? "ALS" : "学术文献系统"}
          </div>
          <Menu
            mode="inline"
            selectedKeys={[location.pathname]}
            onClick={({ key }) => navigate(key)}
            style={{ flexShrink: 0 }}
            items={[
              { key: "/", icon: <FileTextOutlined />, label: "文献库" },
            ]}
          />
          <div style={{ padding: "12px 16px", flexShrink: 0 }}>
            <Upload
              accept=".pdf"
              showUploadList={false}
              beforeUpload={async (file) => {
                try {
                  const lit = await literatureApi.upload(file);
                  message.success(`"${lit.title}" 导入成功`);
                  queryClient.invalidateQueries({ queryKey: ["literatures"] });
                  navigate(`/literature/${lit.id}`);
                } catch {
                  message.error("导入失败，请检查后端是否运行");
                }
                return false;
              }}
            >
              <Button
                type="primary"
                icon={<UploadOutlined />}
                block={!collapsed}
                style={collapsed ? { width: 40, padding: 0 } : {}}
              >
                {collapsed ? "" : "上传 PDF"}
              </Button>
            </Upload>
          </div>
          {/* Spacer pushes settings to bottom */}
          <div style={{ flex: 1 }} />
          <Menu
            mode="inline"
            selectedKeys={[location.pathname]}
            onClick={({ key }) => navigate(key)}
            style={{ flexShrink: 0 }}
            items={[
              { key: "/settings", icon: <SettingOutlined />, label: "设置" },
            ]}
          />
        </div>
      </Sider>
      <Layout>
        <Content
          style={{
            padding: 24,
            background: "#f5f5f5",
            overflow: "auto",
          }}
        >
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}
