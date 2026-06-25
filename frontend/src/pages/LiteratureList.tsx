import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  Card, List, Tag, Typography, Spin, Empty, Input, Button, message, Select, Space,
} from "antd";
import { FileTextOutlined, DeleteOutlined, SearchOutlined, ImportOutlined } from "@ant-design/icons";
import { literatureApi, searchApi } from "../api/client";
import type { Literature, SearchPaper } from "../api/client";

export default function LiteratureList() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [query, setQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [searchResults, setSearchResults] = useState<SearchPaper[]>([]);
  const [searchQueryUsed, setSearchQueryUsed] = useState("");
  const [discipline, setDiscipline] = useState("all");
  const [importingId, setImportingId] = useState<string | null>(null);

  const { data: localPapers, isLoading } = useQuery({
    queryKey: ["literatures"],
    queryFn: () => literatureApi.list(1),
  });

  const handleSearch = async () => {
    if (!query.trim()) return;
    setSearching(true);
    try {
      const res = await searchApi.search(query.trim(), discipline);
      setSearchResults(res.results);
      setSearchQueryUsed(res.search_query);
      if (res.results.length === 0) message.info("未找到相关文献");
    } catch {
      message.error("搜索失败，请检查网络连接");
    }
    setSearching(false);
  };

  const handleImport = async (paper: SearchPaper) => {
    const key = paper.doi || paper.arxiv_id || paper.title;
    setImportingId(key);
    try {
      const res = await searchApi.importPaper(paper);
      message.success(`已导入: ${res.title}`);
      queryClient.invalidateQueries({ queryKey: ["literatures"] });
      // Update the paper's imported status in search results
      setSearchResults((prev) =>
        prev.map((p) =>
          (p.doi || p.arxiv_id || p.title) === key ? { ...p, imported: true } : p
        )
      );
    } catch (e: any) {
      message.error(e?.response?.data?.detail || "导入失败");
    }
    setImportingId(null);
  };

  const authorsText = (paper: SearchPaper) => paper.authors?.slice(0, 3).join(", ") + (paper.authors?.length > 3 ? " et al." : "");

  return (
    <div style={{ maxWidth: 800, margin: "0 auto" }}>
      {/* Search bar */}
      <Card style={{ marginBottom: 16 }}>
        <Space.Compact style={{ width: "100%" }}>
          <Select
            value={discipline}
            onChange={setDiscipline}
            style={{ width: 120 }}
            options={[
              { value: "all", label: "全学科" },
              { value: "physics", label: "物理" },
              { value: "cs", label: "计算机" },
              { value: "medicine", label: "医学" },
              { value: "chemistry", label: "化学" },
              { value: "biology", label: "生物" },
              { value: "social", label: "社科" },
            ]}
          />
          <Input
            placeholder="输入关键词搜索（OpenAlex + Semantic Scholar + arXiv + PubMed）"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onPressEnter={handleSearch}
            size="large"
          />
          <Button
            type="primary"
            icon={<SearchOutlined />}
            onClick={handleSearch}
            loading={searching}
            size="large"
          >
            搜索
          </Button>
        </Space.Compact>
        <div style={{ marginTop: 8 }}>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            数据源: OpenAlex · Semantic Scholar · arXiv · PubMed &nbsp;|&nbsp; 自动去重合并
          </Typography.Text>
        </div>
      </Card>

      {/* Search results */}
      {searchResults.length > 0 && (
        <div style={{ marginBottom: 24 }}>
          <Typography.Title level={5}>
            搜索结果 ({searchResults.length})
            {searchQueryUsed && searchQueryUsed !== query && (
              <Typography.Text type="secondary" style={{ fontSize: 13, fontWeight: 400, marginLeft: 8 }}>
                (英文检索: {searchQueryUsed})
              </Typography.Text>
            )}
          </Typography.Title>
          <List
            dataSource={searchResults}
            renderItem={(paper: SearchPaper) => {
              const key = paper.doi || paper.arxiv_id || paper.title;
              return (
                <List.Item
                  actions={[
                    paper.imported ? (
                      <Tag color="green" key="done">已导入</Tag>
                    ) : (
                      <Button
                        key="import"
                        type="primary"
                        size="small"
                        icon={<ImportOutlined />}
                        loading={importingId === key}
                        onClick={() => handleImport(paper)}
                      >
                        导入
                      </Button>
                    ),
                  ]}
                >
                  <List.Item.Meta
                    title={
                      <Space>
                        <span>{paper.title}</span>
                        {paper.tldr && (
                          <Tag color="orange" style={{ maxWidth: 200 }}>TL;DR</Tag>
                        )}
                      </Space>
                    }
                    description={
                      <div>
                        <Typography.Text type="secondary">
                          {authorsText(paper)}
                        </Typography.Text>
                        <div style={{ marginTop: 4 }}>
                          {paper.year && <Tag color="blue">{paper.year}</Tag>}
                          {paper.journal && <Tag color="green">{paper.journal}</Tag>}
                          <Tag>{paper.source}</Tag>
                          {paper.citation_count > 0 && (
                            <Tag>引用 {paper.citation_count}</Tag>
                          )}
                        </div>
                        {paper.abstract && (
                          <Typography.Paragraph
                            ellipsis={{ rows: 2 }}
                            type="secondary"
                            style={{ marginTop: 4, fontSize: 13 }}
                          >
                            {paper.abstract}
                          </Typography.Paragraph>
                        )}
                      </div>
                    }
                  />
                </List.Item>
              );
            }}
          />
          <Typography.Title level={5} style={{ marginTop: 32 }}>本地文献库</Typography.Title>
        </div>
      )}

      {/* Local literature */}
      {isLoading ? (
        <Spin style={{ display: "block", marginTop: 40 }} />
      ) : !localPapers?.length ? (
        <Empty
          description={searchResults.length === 0 ? "暂无文献，搜索并导入你的第一篇论文" : "暂无文献"}
          style={{ marginTop: 40 }}
        />
      ) : (
        <List
          dataSource={localPapers}
          renderItem={(item: Literature) => (
            <List.Item
              actions={[
                <Button
                  key="delete"
                  type="text"
                  danger
                  icon={<DeleteOutlined />}
                  onClick={async () => {
                    await literatureApi.delete(item.id);
                    queryClient.invalidateQueries({ queryKey: ["literatures"] });
                  }}
                />,
              ]}
            >
              <Card
                hoverable
                style={{ width: "100%" }}
                onClick={() => navigate(`/literature/${item.id}`)}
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
      )}
    </div>
  );
}
