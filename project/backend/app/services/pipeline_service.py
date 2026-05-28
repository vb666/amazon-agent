"""
Pipeline 编排服务 - 多Agent自动流水线核心
"""

import asyncio
import json
from datetime import datetime
from typing import Optional, Dict, List
from loguru import logger
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import async_session_factory
from app.models.pipeline import Pipeline, PipelineStage
from app.schemas.pipeline import PipelineStartRequest


# 流水线阶段顺序
STAGE_ORDER = ["research", "title", "image", "validate", "publish"]
# 需要人工审核的阶段
CHECKPOINT_STAGES = {"title", "validate"}


class PipelineService:
    """流水线编排器"""

    # pipeline_id -> list of asyncio.Queue for SSE
    _event_queues: Dict[int, List[asyncio.Queue]] = {}

    # ---- SSE 事件系统 ----

    def subscribe(self, pipeline_id: int) -> asyncio.Queue:
        queue = asyncio.Queue()
        if pipeline_id not in self._event_queues:
            self._event_queues[pipeline_id] = []
        self._event_queues[pipeline_id].append(queue)
        return queue

    def unsubscribe(self, pipeline_id: int, queue: asyncio.Queue):
        if pipeline_id in self._event_queues:
            self._event_queues[pipeline_id] = [
                q for q in self._event_queues[pipeline_id] if q is not queue
            ]
            if not self._event_queues[pipeline_id]:
                del self._event_queues[pipeline_id]

    async def _emit_event(self, pipeline_id: int, event_type: str, data: dict):
        event = {"type": event_type, "pipeline_id": pipeline_id, "data": data, "timestamp": datetime.now().isoformat()}
        logger.info(f"[Pipeline {pipeline_id}] Event: {event_type}")
        if pipeline_id in self._event_queues:
            for queue in self._event_queues[pipeline_id]:
                await queue.put(event)

    # ---- 公共 API ----

    async def start_pipeline(self, request: PipelineStartRequest) -> dict:
        """启动流水线"""
        async with async_session_factory() as db:
            # 获取第一个可用的 store_id
            store_id = request.store_id
            if not store_id:
                from app.models.store import Store
                store_result = await db.execute(select(Store).limit(1))
                store = store_result.scalar_one_or_none()
                store_id = store.id if store else None

            # 创建 Pipeline
            pipeline = Pipeline(
                input_type=request.input_type,
                input_value=request.input_value,
                store_id=store_id,
                status="pending",
                current_stage="research",
                context={},
            )
            db.add(pipeline)
            await db.flush()

            # 创建所有阶段记录
            for stage_name in STAGE_ORDER:
                stage = PipelineStage(
                    pipeline_id=pipeline.id,
                    stage_name=stage_name,
                    status="pending",
                )
                db.add(stage)

            await db.commit()
            await db.refresh(pipeline)

            pipeline_id = pipeline.id

        # 后台启动流水线
        asyncio.create_task(self._run_pipeline(pipeline_id))

        # 重新查询返回完整数据
        return await self.get_pipeline(pipeline_id)

    async def get_pipeline(self, pipeline_id: int) -> Optional[dict]:
        """查询流水线状态"""
        async with async_session_factory() as db:
            result = await db.execute(
                select(Pipeline)
                .options(selectinload(Pipeline.stages))
                .where(Pipeline.id == pipeline_id)
            )
            pipeline = result.scalar_one_or_none()
            if not pipeline:
                return None

            stages = list(pipeline.stages)

            return {
                "id": pipeline.id,
                "product_id": pipeline.product_id,
                "input_type": pipeline.input_type,
                "input_value": pipeline.input_value,
                "store_id": pipeline.store_id,
                "status": pipeline.status,
                "current_stage": pipeline.current_stage,
                "context": pipeline.context or {},
                "stages": [
                    {
                        "id": s.id,
                        "stage_name": s.stage_name,
                        "status": s.status,
                        "input_data": s.input_data or {},
                        "output_data": s.output_data or {},
                        "error_message": s.error_message,
                        "started_at": s.started_at.isoformat() if s.started_at else None,
                        "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                        "retry_count": s.retry_count,
                    }
                    for s in stages
                ],
                "created_at": pipeline.created_at.isoformat() if pipeline.created_at else None,
                "updated_at": pipeline.updated_at.isoformat() if pipeline.updated_at else None,
                "completed_at": pipeline.completed_at.isoformat() if pipeline.completed_at else None,
            }

    async def list_pipelines(self, page: int = 1, page_size: int = 20) -> dict:
        """列出所有流水线（分页）"""
        async with async_session_factory() as db:
            from sqlalchemy import func
            # Count total
            count_result = await db.execute(select(func.count(Pipeline.id)))
            total = count_result.scalar() or 0

            # Paginated query
            result = await db.execute(
                select(Pipeline)
                .order_by(Pipeline.id.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            pipelines = result.scalars().all()
            return {
                "items": [
                    {
                        "id": p.id,
                        "input_type": p.input_type,
                        "input_value": p.input_value,
                        "status": p.status,
                        "current_stage": p.current_stage,
                        "created_at": p.created_at.isoformat() if p.created_at else None,
                    }
                    for p in pipelines
                ],
                "total": total,
                "page": page,
                "page_size": page_size,
            }

    async def approve_stage(self, pipeline_id: int, stage_name: str, approved: bool, feedback: str = None, selected_title_id: int = None) -> dict:
        """人工审核阶段"""
        async with async_session_factory() as db:
            # 获取 pipeline
            result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
            pipeline = result.scalar_one_or_none()
            if not pipeline:
                return {"error": "Pipeline not found"}

            # 获取阶段
            stage_result = await db.execute(
                select(PipelineStage).where(
                    PipelineStage.pipeline_id == pipeline_id,
                    PipelineStage.stage_name == stage_name,
                )
            )
            stage = stage_result.scalar_one_or_none()
            if not stage:
                return {"error": f"Stage '{stage_name}' not found"}

            if approved:
                stage.status = "completed"
                if selected_title_id and stage_name == "title":
                    ctx = pipeline.context or {}
                    ctx["selected_title_id"] = selected_title_id
                    pipeline.context = ctx
                await self._emit_event(pipeline_id, "stage_approved", {"stage": stage_name, "feedback": feedback})
            else:
                stage.status = "failed"
                stage.error_message = feedback or "Rejected by user"
                pipeline.status = "paused"
                await self._emit_event(pipeline_id, "stage_rejected", {"stage": stage_name, "feedback": feedback})

            await db.commit()

        # 如果通过，继续下一阶段
        if approved:
            asyncio.create_task(self._continue_pipeline(pipeline_id, stage_name))

        return {"success": True, "approved": approved}

    async def retry_stage(self, pipeline_id: int, stage_name: str) -> dict:
        """重试失败阶段"""
        async with async_session_factory() as db:
            result = await db.execute(
                select(PipelineStage).where(
                    PipelineStage.pipeline_id == pipeline_id,
                    PipelineStage.stage_name == stage_name,
                )
            )
            stage = result.scalar_one_or_none()
            if not stage:
                return {"error": f"Stage '{stage_name}' not found"}

            stage.status = "pending"
            stage.error_message = None
            stage.retry_count += 1

            # 更新 pipeline 状态
            await db.execute(
                update(Pipeline).where(Pipeline.id == pipeline_id).values(status="running", current_stage=stage_name)
            )
            await db.commit()

        asyncio.create_task(self._run_stage(pipeline_id, stage_name))
        return {"success": True}

    async def cancel_pipeline(self, pipeline_id: int) -> dict:
        """取消流水线"""
        async with async_session_factory() as db:
            await db.execute(
                update(Pipeline).where(Pipeline.id == pipeline_id).values(status="cancelled")
            )
            await db.commit()

        await self._emit_event(pipeline_id, "pipeline_cancelled", {})
        return {"success": True}

    # ---- 内部执行逻辑 ----

    async def _is_pipeline_cancelled(self, pipeline_id: int) -> bool:
        """检查流水线是否已被取消或失败"""
        async with async_session_factory() as db:
            result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
            pipeline = result.scalar_one_or_none()
            return not pipeline or pipeline.status in ("cancelled", "failed")

    async def _check_checkpoint_pause(self, pipeline_id: int, stage_name: str) -> bool:
        """
        检查当前阶段是否为检查点，如果是则暂停流水线等待人工审核。

        Returns:
            True 如果流水线已暂停，False 如果无需暂停
        """
        if stage_name not in CHECKPOINT_STAGES:
            return False

        async with async_session_factory() as db:
            stage_result = await db.execute(
                select(PipelineStage).where(
                    PipelineStage.pipeline_id == pipeline_id,
                    PipelineStage.stage_name == stage_name,
                )
            )
            stage = stage_result.scalar_one_or_none()
            if stage and stage.status == "completed":
                stage.status = "waiting_approval"
                await db.execute(
                    update(Pipeline).where(Pipeline.id == pipeline_id).values(
                        status="paused", current_stage=stage_name
                    )
                )
                await db.commit()
                await self._emit_event(pipeline_id, "waiting_approval", {"stage": stage_name})
                return True
        return False

    async def _execute_stages(self, pipeline_id: int, stages: List[str]):
        """
        按顺序执行一组流水线阶段。处理取消检查、阶段执行和检查点暂停。

        Args:
            pipeline_id: 流水线ID
            stages: 要执行的阶段名称列表
        """
        for stage_name in stages:
            if await self._is_pipeline_cancelled(pipeline_id):
                return

            await self._run_stage(pipeline_id, stage_name)

            if await self._check_checkpoint_pause(pipeline_id, stage_name):
                return  # 暂停，等待人工审核

        # 全部完成
        async with async_session_factory() as db:
            await db.execute(
                update(Pipeline).where(Pipeline.id == pipeline_id).values(
                    status="completed", completed_at=datetime.now()
                )
            )
            await db.commit()

        await self._emit_event(pipeline_id, "pipeline_completed", {})

    async def _run_pipeline(self, pipeline_id: int):
        """运行完整流水线"""
        try:
            await self._emit_event(pipeline_id, "pipeline_started", {})
            async with async_session_factory() as db:
                await db.execute(
                    update(Pipeline).where(Pipeline.id == pipeline_id).values(status="running")
                )
                await db.commit()

            await self._execute_stages(pipeline_id, STAGE_ORDER)

        except Exception as e:
            logger.error(f"Pipeline {pipeline_id} failed: {e}")
            async with async_session_factory() as db:
                await db.execute(
                    update(Pipeline).where(Pipeline.id == pipeline_id).values(status="failed")
                )
                await db.commit()
            await self._emit_event(pipeline_id, "pipeline_failed", {"error": str(e)})

    async def _continue_pipeline(self, pipeline_id: int, from_stage: str):
        """从指定阶段继续执行流水线"""
        try:
            async with async_session_factory() as db:
                await db.execute(
                    update(Pipeline).where(Pipeline.id == pipeline_id).values(status="running")
                )
                await db.commit()

            start_idx = STAGE_ORDER.index(from_stage) + 1
            await self._execute_stages(pipeline_id, STAGE_ORDER[start_idx:])

        except Exception as e:
            logger.error(f"Pipeline {pipeline_id} continue failed: {e}")
            async with async_session_factory() as db:
                await db.execute(
                    update(Pipeline).where(Pipeline.id == pipeline_id).values(status="failed")
                )
                await db.commit()
            await self._emit_event(pipeline_id, "pipeline_failed", {"error": str(e)})

    async def _run_stage(self, pipeline_id: int, stage_name: str):
        """执行单个阶段"""
        logger.info(f"[Pipeline {pipeline_id}] Running stage: {stage_name}")

        # 更新阶段状态为 running
        async with async_session_factory() as db:
            await db.execute(
                update(PipelineStage).where(
                    PipelineStage.pipeline_id == pipeline_id,
                    PipelineStage.stage_name == stage_name,
                ).values(status="running", started_at=datetime.now())
            )
            await db.execute(
                update(Pipeline).where(Pipeline.id == pipeline_id).values(current_stage=stage_name)
            )
            await db.commit()

        await self._emit_event(pipeline_id, "stage_started", {"stage": stage_name})

        try:
            # 获取 pipeline context
            async with async_session_factory() as db:
                result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
                pipeline = result.scalar_one_or_none()
                context = pipeline.context or {}

            # 根据阶段名称执行
            if stage_name == "research":
                output = await self._exec_research(pipeline_id, context)
            elif stage_name == "title":
                output = await self._exec_title(pipeline_id, context)
            elif stage_name == "image":
                output = await self._exec_image(pipeline_id, context)
            elif stage_name == "validate":
                output = await self._exec_validate(pipeline_id, context)
            elif stage_name == "publish":
                output = await self._exec_publish(pipeline_id, context)
            else:
                output = {"error": f"Unknown stage: {stage_name}"}

            # 更新阶段为 completed，写入 output
            async with async_session_factory() as db:
                await db.execute(
                    update(PipelineStage).where(
                        PipelineStage.pipeline_id == pipeline_id,
                        PipelineStage.stage_name == stage_name,
                    ).values(status="completed", output_data=output, completed_at=datetime.now())
                )
                # 更新 context
                ctx_result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
                p = ctx_result.scalar_one_or_none()
                ctx = p.context or {}
                ctx[stage_name] = output
                await db.execute(
                    update(Pipeline).where(Pipeline.id == pipeline_id).values(context=ctx)
                )
                await db.commit()

            await self._emit_event(pipeline_id, "stage_completed", {"stage": stage_name, "data": output})

        except Exception as e:
            logger.error(f"[Pipeline {pipeline_id}] Stage {stage_name} failed: {e}")
            async with async_session_factory() as db:
                await db.execute(
                    update(PipelineStage).where(
                        PipelineStage.pipeline_id == pipeline_id,
                        PipelineStage.stage_name == stage_name,
                    ).values(status="failed", error_message=str(e), completed_at=datetime.now())
                )
                await db.commit()
            await self._emit_event(pipeline_id, "stage_failed", {"stage": stage_name, "error": str(e)})
            raise

    # ---- 阶段执行器 ----

    async def _exec_research(self, pipeline_id: int, context: dict) -> dict:
        """
        选品阶段 - 调用采集器获取商品信息

        Supports two input modes:
        - 'url': Crawl product details from a 1688 URL
        - 'keyword': Search 1688 suppliers and Amazon competitors in parallel,
          then run AI market analysis

        Returns a dict with product_info, competitors, suppliers, selling_points,
        and optionally AI analysis fields (opportunity_score, competition_level, etc.).
        Falls back to basic data if crawlers or AI analysis fail.
        """
        await self._emit_event(pipeline_id, "stage_progress", {"stage": "research", "message": "正在采集商品数据..."})

        input_type = context.get("_input_type", "keyword")
        input_value = context.get("_input_value", "")

        if not input_value:
            raise ValueError("未提供输入值（关键词或 URL）")

        result = {
            "product_info": {},
            "competitors": [],
            "suppliers": [],
            "selling_points": [],
        }

        if input_type == "url":
            # ---- URL 模式：从 1688 商品链接采集详情 ----
            await self._emit_event(pipeline_id, "stage_progress", {
                "stage": "research",
                "message": f"正在从 1688 采集商品详情..."
            })

            crawler = None
            try:
                from utils.crawlers.alibaba_playwright import AlibabaPlaywrightCrawler
                crawler = AlibabaPlaywrightCrawler()

                # 使用超时保护
                detail = await asyncio.wait_for(
                    crawler.get_product_detail(input_value),
                    timeout=60,
                )

                if "error" in detail:
                    raise RuntimeError(detail["error"])

                result["product_info"] = {
                    "title_cn": detail.get("title", ""),
                    "category": "家居厨房",
                    "brand": detail.get("supplier", ""),
                    "source_url": input_value,
                    "images": detail.get("images", []),
                    "price": detail.get("price", ""),
                }
                result["suppliers"] = [{"name": detail.get("supplier", ""), "title": detail.get("title", "")}]
                result["selling_points"] = [detail.get("title", "")[:100]]

                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": f"1688 采集成功: {detail.get('title', '')[:50]}..."
                })

            except asyncio.TimeoutError:
                logger.error(f"1688 crawl timed out for URL: {input_value}")
                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": "1688 采集超时，使用基础数据继续"
                })
                result["product_info"] = {
                    "title_cn": input_value,
                    "source_url": input_value,
                }

            except Exception as e:
                logger.error(f"1688 crawl failed for URL {input_value}: {e}")
                await self._emit_event(pipeline_id, "stage_error", {
                    "stage": "research",
                    "message": f"1688 采集失败: {str(e)[:100]}"
                })
                result["product_info"] = {
                    "title_cn": input_value,
                    "source_url": input_value,
                }

            finally:
                if crawler:
                    try:
                        await crawler._close_browser()
                    except Exception:
                        pass

        elif input_type == "keyword":
            # ---- 关键词模式：同时从 1688 和 Amazon 采集 + AI 分析 ----
            await self._emit_event(pipeline_id, "stage_progress", {
                "stage": "research",
                "message": f"正在搜索 '{input_value}' 相关商品..."
            })

            # 1. 从 1688 搜索供应商（异步）
            await self._emit_event(pipeline_id, "stage_progress", {
                "stage": "research",
                "message": "正在搜索 1688 供应商..."
            })
            suppliers = []
            crawler_1688 = None
            try:
                from utils.crawlers.alibaba_playwright import AlibabaPlaywrightCrawler
                crawler_1688 = AlibabaPlaywrightCrawler()

                suppliers = await asyncio.wait_for(
                    crawler_1688.search_products(input_value, max_results=3),
                    timeout=60,
                )

                for s in suppliers:
                    await self._emit_event(pipeline_id, "stage_progress", {
                        "stage": "research",
                        "message": f"1688 供应商: {s.get('title', '')[:50]}..."
                    })

                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": f"1688 找到 {len(suppliers)} 个供应商"
                })

            except asyncio.TimeoutError:
                logger.warning(f"1688 search timed out for keyword: {input_value}")
                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": "1688 搜索超时，跳过供应商数据"
                })

            except Exception as e:
                logger.warning(f"1688 search failed for keyword '{input_value}': {e}")
                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": f"1688 搜索失败: {str(e)[:80]}"
                })

            finally:
                if crawler_1688:
                    try:
                        await crawler_1688._close_browser()
                    except Exception:
                        pass

            # 2. 从 Amazon 搜索竞品（异步）
            await self._emit_event(pipeline_id, "stage_progress", {
                "stage": "research",
                "message": "正在搜索 Amazon 竞品..."
            })
            competitors = []
            crawler_amazon = None
            try:
                from utils.crawlers.amazon_playwright import AmazonPlaywrightCrawler
                crawler_amazon = AmazonPlaywrightCrawler()

                competitors = await asyncio.wait_for(
                    crawler_amazon.search_products(input_value, max_results=3),
                    timeout=60,
                )

                for c in competitors:
                    await self._emit_event(pipeline_id, "stage_progress", {
                        "stage": "research",
                        "message": f"Amazon 竞品: {c.get('title', '')[:50]}..."
                    })

                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": f"Amazon 找到 {len(competitors)} 个竞品"
                })

            except asyncio.TimeoutError:
                logger.warning(f"Amazon search timed out for keyword: {input_value}")
                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": "Amazon 搜索超时，跳过竞品数据"
                })

            except Exception as e:
                logger.warning(f"Amazon search failed for keyword '{input_value}': {e}")
                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": f"Amazon 搜索失败: {str(e)[:80]}"
                })

            finally:
                if crawler_amazon:
                    try:
                        await crawler_amazon._close_browser()
                    except Exception:
                        pass

            # 3. AI 综合分析
            await self._emit_event(pipeline_id, "stage_progress", {
                "stage": "research",
                "message": "AI 正在综合分析市场..."
            })

            ai_result = await self._analyze_market(input_value, competitors, suppliers)

            if ai_result:
                result["product_info"] = {
                    "title_cn": ai_result.get("title_cn", input_value),
                    "title_en": ai_result.get("title_en", input_value),
                    "category": ai_result.get("category", "Home & Kitchen"),
                    "brand": ai_result.get("brand", ""),
                    "source_url": "",
                    "images": suppliers[0].get("image", "") if suppliers else "",
                    "price_range": ai_result.get("price_range", ""),
                    "cost_range": ai_result.get("cost_range", ""),
                    "profit_margin": ai_result.get("profit_margin", ""),
                    "target_market": ai_result.get("target_market", ""),
                }
                result["selling_points"] = ai_result.get("selling_points", ["High Quality", "Modern Design"])
                result["opportunity_score"] = ai_result.get("opportunity_score", 5)
                result["competition_level"] = ai_result.get("competition_level", "medium")
                result["analysis_summary"] = ai_result.get("analysis_summary", "")

                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": f"分析完成 | 机会评分: {ai_result.get('opportunity_score', 5)}/10 | 竞品: {len(competitors)}个 | 供应商: {len(suppliers)}个"
                })
            else:
                # AI 分析失败，使用基础 fallback 数据
                logger.warning("AI analysis returned no result, using fallback data")
                result["product_info"] = {
                    "title_cn": input_value,
                    "title_en": input_value,
                    "category": "Home & Kitchen",
                    "brand": "",
                    "source_url": "",
                }
                result["selling_points"] = ["High Quality", "Modern Design", "Durable Material"]

                await self._emit_event(pipeline_id, "stage_progress", {
                    "stage": "research",
                    "message": f"AI 分析失败，使用基础数据 | 竞品: {len(competitors)}个 | 供应商: {len(suppliers)}个"
                })

            result["competitors"] = competitors
            result["suppliers"] = suppliers

        else:
            raise ValueError(f"不支持的输入类型: {input_type}")

        # 将 input_type 和 input_value 也传出去供后续阶段使用
        result["_input_type"] = input_type
        result["_input_value"] = input_value

        return result

    async def _analyze_market(self, keyword: str, competitors: list, suppliers: list) -> Optional[dict]:
        """
        调用 AI 分析市场数据，返回分析结果。
        失败时返回 None，由调用方决定 fallback 策略。
        """
        try:
            from app.core.llm_factory import create_llm
            llm = create_llm(temperature=0.7)

            # 构建竞品摘要
            competitor_summary = ""
            for i, c in enumerate(competitors[:3]):
                competitor_summary += f"\n竞品{i+1}: {c.get('title', '')[:80]}\n"
                competitor_summary += f"  价格: ${c.get('price', 0)}, 评分: {c.get('rating', 0)}, 评价数: {c.get('review_count', 0)}, BSR: {c.get('bsr', 0)}"

            supplier_summary = ""
            for i, s in enumerate(suppliers[:2]):
                supplier_summary += f"\n供应商{i+1}: {s.get('title', '')[:80]}\n"
                supplier_summary += f"  价格: {s.get('price', {})}, 供应商: {s.get('supplier', {}).get('name', '未知')}"

            prompt = f"""你是一位 Amazon 跨境电商选品专家。请根据以下数据提供选品建议。

产品关键词：{keyword}

Amazon 竞品数据：{competitor_summary if competitor_summary else '暂无竞品数据'}

1688 供应商数据：{supplier_summary if supplier_summary else '暂无供应商数据'}

请返回 JSON 格式：
{{
    "title_cn": "中文产品名称",
    "title_en": "English product name",
    "category": "Amazon 品类",
    "brand": "建议品牌名",
    "selling_points": ["卖点1", "卖点2", "卖点3", "卖点4", "卖点5"],
    "target_market": "目标市场",
    "price_range": "建议售价区间(USD)",
    "cost_range": "成本区间(CNY)",
    "profit_margin": "预估利润率",
    "competition_level": "low/medium/high",
    "opportunity_score": 1-10,
    "analysis_summary": "市场分析摘要"
}}

只返回 JSON，不要其他文字。"""

            response = await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(None, lambda: llm.invoke(prompt)),
                timeout=30,
            )

            content = response.content
            if "```" in content:
                import re
                match = re.search(r'```(?:json)?\s*([\s\S]*?)```', content)
                if match:
                    content = match.group(1).strip()

            ai_result = json.loads(content)
            logger.info(f"AI market analysis completed: opportunity_score={ai_result.get('opportunity_score', 'N/A')}")
            return ai_result

        except asyncio.TimeoutError:
            logger.warning("AI market analysis timed out (30s)")
            return None

        except json.JSONDecodeError as e:
            logger.warning(f"AI market analysis returned invalid JSON: {e}")
            return None

        except Exception as e:
            logger.warning(f"AI market analysis failed: {e}")
            return None

    async def _exec_title(self, pipeline_id: int, context: dict) -> dict:
        """
        标题阶段 - 调用 AI 生成 Amazon 商品标题

        Reads product_info and selling_points from the research stage context,
        then delegates to AIService.generate_titles().
        """
        await self._emit_event(pipeline_id, "stage_progress", {"stage": "title", "message": "AI 正在生成标题..."})

        research_data = context.get("research", {})
        product_info = research_data.get("product_info", {})
        selling_points = research_data.get("selling_points", [])

        product_type = product_info.get("title_cn", "") or product_info.get("title_en", "Product")
        keywords = selling_points[:3] if selling_points else ["product"]

        from app.services.ai_service import AIService
        titles = await AIService.generate_titles(
            product_type=product_type,
            selling_points=selling_points,
            target_keywords=keywords,
            count=5,
            language="en",
        )

        return {"titles": titles}

    async def _exec_image(self, pipeline_id: int, context: dict) -> dict:
        """
        图片阶段 - 生成商品图片 (main, scene, info)

        Uses image_gen_service to generate three types of product images.
        Each image type is generated independently; failures for one type
        do not block the others.
        """
        await self._emit_event(pipeline_id, "stage_progress", {"stage": "image", "message": "正在生成商品图片..."})

        research_data = context.get("research", {})
        product_info = research_data.get("product_info", {})
        product_name = product_info.get("title_cn", "") or product_info.get("title_en", "Product")
        product_type = product_info.get("category", "Home & Kitchen")

        from app.services.image_gen_service import image_gen_service

        images = {}

        # 生成主图
        await self._emit_event(pipeline_id, "stage_progress", {"stage": "image", "message": "生成主图中..."})
        try:
            main_image = await image_gen_service.generate_product_main_image(
                product_name=product_name, product_type=product_type
            )
            images["main"] = main_image
        except Exception as e:
            logger.warning(f"Main image generation failed: {e}")
            images["main"] = None

        # 生成场景图
        await self._emit_event(pipeline_id, "stage_progress", {"stage": "image", "message": "生成场景图中..."})
        try:
            scene_image = await image_gen_service.generate_product_scene_image(
                product_name=product_name, scene="kitchen"
            )
            images["scene"] = scene_image
        except Exception as e:
            logger.warning(f"Scene image generation failed: {e}")
            images["scene"] = None

        # 生成信息图
        await self._emit_event(pipeline_id, "stage_progress", {"stage": "image", "message": "生成信息图中..."})
        try:
            features = research_data.get("selling_points", ["High Quality", "Modern Design", "Durable"])
            info_image = await image_gen_service.generate_info_graphic(
                product_name=product_name, features=features
            )
            images["info"] = info_image
        except Exception as e:
            logger.warning(f"Info image generation failed: {e}")
            images["info"] = None

        return {"images": images}

    async def _exec_validate(self, pipeline_id: int, context: dict) -> dict:
        """
        校验阶段 - 合规性检查

        Validates the selected title against Amazon listing rules
        (prohibited words, length limits, formatting requirements).
        """
        await self._emit_event(pipeline_id, "stage_progress", {"stage": "validate", "message": "正在进行合规校验..."})

        title_data = context.get("title", {})
        titles = title_data.get("titles", [])

        if not titles:
            return {"score": 0, "issues": [{"field": "title", "message": "No titles generated", "severity": "CRITICAL"}], "is_valid": False}

        # 使用第一个标题进行校验（或者使用用户选择的）
        selected_idx = 0
        selected_title = titles[selected_idx].get("content", "")

        from app.validators.listing_validator import listing_validator
        validation = listing_validator.validate_title(selected_title)

        # ValidationResult 是 dataclass，用 to_dict() 转换
        return {
            **validation.to_dict(),
            "validated_title": selected_title,
        }

    async def _exec_publish(self, pipeline_id: int, context: dict) -> dict:
        """上架阶段 - 创建 Listing"""
        await self._emit_event(pipeline_id, "stage_progress", {"stage": "publish", "message": "正在创建 Listing..."})

        # 这里调用 RPA 上架，但目前先模拟
        research_data = context.get("research", {})
        product_info = research_data.get("product_info", {})
        title_data = context.get("title", {})
        titles = title_data.get("titles", [])
        image_data = context.get("image", {})
        images = image_data.get("images", {})

        selected_title = titles[0].get("content", "") if titles else ""

        # 保存到数据库
        async with async_session_factory() as db:
            from app.models.product import Product
            from app.models.sku import SKU
            from app.models.title import Title
            from app.models.listing import Listing

            # 创建 Product
            product = Product(
                store_id=context.get("_store_id", 1),
                title_cn=product_info.get("title_cn", ""),
                title_en=selected_title,
                category=product_info.get("category", ""),
                brand=product_info.get("brand", ""),
                source_url=product_info.get("source_url", ""),
                source_platform="pipeline",
                selling_points=research_data.get("selling_points", []),
                status="ready",
            )
            db.add(product)
            await db.flush()

            # 创建 SKU
            sku = SKU(
                product_id=product.id,
                sku=f"PIPE-{pipeline_id}-{product.id}",
                price=0,
                status="active",
            )
            db.add(sku)
            await db.flush()

            # 创建 Title
            title = Title(
                product_id=product.id,
                content=selected_title,
                language="en",
                score=8.0,
                source="ai",
                is_used=True,
            )
            db.add(title)
            await db.flush()

            # 创建 Listing
            listing = Listing(
                sku_id=sku.id,
                title_id=title.id,
                status="pending_review",
            )
            db.add(listing)
            await db.commit()

            # 更新 pipeline 的 product_id
            await db.execute(
                update(Pipeline).where(Pipeline.id == pipeline_id).values(product_id=product.id)
            )
            await db.commit()

        return {
            "product_id": product.id,
            "sku_id": sku.id,
            "title_id": title.id,
            "listing_id": listing.id,
            "status": "pending_review",
        }


# 全局单例
pipeline_service = PipelineService()
