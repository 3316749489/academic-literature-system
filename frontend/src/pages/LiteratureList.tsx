import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Card, List, Tag, Typography, Spin, Empty, Popconfirm } from "antd";
import { FileTextOutlined, DeleteOutlined } from "@ant-design/icons";
import { literatureApi, Literature } from "../api/client";

export default function LiteratureList() {
  const navigate = useNavigate();
  const { data, isLoading, refetch } = useQuery({
    queryKey: ["literatures"],
    queryFn: () => literatureApi.list(1),
  });

  if (isLoading) return <Spin style={{ display: "block", marginTop: 80 }} />;
  if (!data?.length)
    return <Empty description="暂无文献，上传一篇 PDF 开始" style={{ marginTop: 80 }} />;

  return (
    <List
      grid={{ gutter: 16, column: 1 }}
      dataSource={data}
      renderItem={(item: Literature) => (
        <List.Item>
          <Card
            hoverable
            onClick={() => navigate(`/literature/${item.id}`)}
            actions={[
              <Popconfirm
                title="确定删除这篇文献？"
                onConfirm={async (e) => {
                  e?.stopPropagation();
                  await literatureApi.delete(item.id);
                  refetch();
                }}
                onCancel={(e) => e?.stopPropagation()}
              >
                <DeleteOutlined
                  key="delete"
                  onClick={(e) => e.stopPropagation()}
                />
              </Popconfirm>,
            ]}
          >
            <Card.Meta
              avatar={<FileTextOutlined style={{ fontSize: 24, color: "#1677ff" }} />}
              title={
                <Typography.Title level={5} ellipsis style={{ margin: 0 }}>
                  {item.title}
                </Typography.Title>
              }
              description={
                <div>
                  <Typography.Text type="secondary">
                    {item.authors || "未知作者"}
                  </Typography.Text>
                  <div style={{ marginTop: 4 }}>
                    {item.year && <Tag color="blue">{item.year}</Tag>}
                    {item.source && <Tag>{item.source}</Tag>}
                    {item.journal && <Tag color="green">{item.journal}</Tag>}
                  </div>
                </div>
              }
            />
          </Card>
        </List.Item>
      )}
    />
  );
}
