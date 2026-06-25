import { useState } from "react";
import { Outlet, useNavigate, useLocation } from "react-router-dom";
import { Layout, Menu, Upload, message } from "antd";
import {
  FileTextOutlined,
  UploadOutlined,
  PlusOutlined,
  MessageOutlined,
} from "@ant-design/icons";
import { useQueryClient } from "@tanstack/react-query";
import { literatureApi, ragApi } from "../api/client";

const { Sider, Content, Header } = Layout;

export default function MainLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();

  const handleUpload = async (file: File) => {
    try {
      const lit = await literatureApi.upload(file);
      message.success(`"${lit.title}" 导入成功`);
      queryClient.invalidateQueries({ queryKey: ["literatures"] });
      navigate(`/literature/${lit.id}`);
    } catch {
      message.error("导入失败");
    }
    return false; // prevent default upload
  };

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        style={{ background: "#fff" }}
      >
        <div
          style={{
            height: 48,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontWeight: 700,
            fontSize: collapsed ? 14 : 16,
            borderBottom: "1px solid #f0f0f0",
          }}
        >
          {collapsed ? "ALS" : "学术文献系统"}
        </div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          onClick={({ key }) => navigate(key)}
          items={[
            { key: "/", icon: <FileTextOutlined />, label: "文献库" },
            {
              key: "upload",
              icon: <UploadOutlined />,
              label: (
                <label style={{ cursor: "pointer", display: "block" }}>
                  <input
                    type="file"
                    accept=".pdf"
                    hidden
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) handleUpload(file);
                    }}
                  />
                  上传 PDF
                </label>
              ),
            },
          ]}
        />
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
