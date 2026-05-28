"""
Amazon Listing 合规校验器

基于 Amazon 官方规则校验 Listing 各项内容
"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

from app.validators.prohibited_words import (
    get_prohibited_words,
    PROHIBITED_CHARS,
    CATEGORY_REQUIREMENTS,
)


class Severity(str, Enum):
    """问题严重程度"""
    CRITICAL = "critical"  # 必须修复
    WARNING = "warning"    # 建议修复
    INFO = "info"          # 仅供参考


@dataclass
class ValidationIssue:
    """校验问题"""
    field: str
    message: str
    severity: Severity
    value: Optional[str] = None


@dataclass
class ValidationResult:
    """校验结果"""
    is_valid: bool
    issues: List[ValidationIssue]
    score: int  # 0-100
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "score": self.score,
            "issues": [
                {
                    "field": i.field,
                    "message": i.message,
                    "severity": i.severity.value,
                }
                for i in self.issues
            ],
        }


class AmazonListingValidator:
    """Amazon Listing 合规校验器"""
    
    def __init__(self):
        self.prohibited_words = get_prohibited_words()
    
    def validate_title(
        self,
        title: str,
        marketplace: str = "US"
    ) -> ValidationResult:
        """
        校验标题
        
        Args:
            title: 标题文本
            marketplace: 站点
        
        Returns:
            校验结果
        """
        issues = []
        
        # 1. 空标题检查
        if not title or not title.strip():
            issues.append(ValidationIssue(
                field="title",
                message="标题不能为空",
                severity=Severity.CRITICAL,
            ))
            return ValidationResult(is_valid=False, issues=issues, score=0)
        
        # 2. 长度检查
        if len(title) > 200:
            issues.append(ValidationIssue(
                field="title",
                message=f"标题长度 {len(title)} 字符，超过 200 字符限制",
                severity=Severity.CRITICAL,
                value=title[:50] + "...",
            ))
        elif len(title) > 150:
            issues.append(ValidationIssue(
                field="title",
                message=f"标题长度 {len(title)} 字符，建议 80-150 字符（移动端可能截断）",
                severity=Severity.WARNING,
            ))
        elif len(title) < 20:
            issues.append(ValidationIssue(
                field="title",
                message="标题过短，建议包含品牌+关键词+特征+规格",
                severity=Severity.WARNING,
            ))
        
        # 3. 违禁词检查
        title_lower = title.lower()
        found_prohibited = []
        for word in self.prohibited_words:
            if word.lower() in title_lower:
                found_prohibited.append(word)
        
        if found_prohibited:
            issues.append(ValidationIssue(
                field="title",
                message=f"标题包含违禁词: {', '.join(found_prohibited)}",
                severity=Severity.CRITICAL,
                value=str(found_prohibited),
            ))
        
        # 4. 特殊符号检查
        found_chars = [c for c in title if c in PROHIBITED_CHARS]
        if found_chars:
            issues.append(ValidationIssue(
                field="title",
                message=f"标题包含禁止的特殊符号: {''.join(set(found_chars))}",
                severity=Severity.CRITICAL,
                value=''.join(set(found_chars)),
            ))
        
        # 5. 全大写检查
        if title == title.upper() and len(title) > 5:
            issues.append(ValidationIssue(
                field="title",
                message="标题不应全大写",
                severity=Severity.CRITICAL,
            ))
        
        # 6. 首字母大写检查
        words = title.split()
        if words and words[0][0].islower():
            issues.append(ValidationIssue(
                field="title",
                message="标题首单词首字母应大写",
                severity=Severity.WARNING,
            ))
        
        # 计算分数
        score = 100
        for issue in issues:
            if issue.severity == Severity.CRITICAL:
                score -= 30
            elif issue.severity == Severity.WARNING:
                score -= 10
        score = max(0, score)
        
        is_valid = not any(i.severity == Severity.CRITICAL for i in issues)
        return ValidationResult(is_valid=is_valid, issues=issues, score=score)
    
    def validate_bullet_points(
        self,
        bullets: List[str]
    ) -> ValidationResult:
        """
        校验五点描述
        
        Args:
            bullets: 五点描述列表
        
        Returns:
            校验结果
        """
        issues = []
        
        # 1. 数量检查
        if len(bullets) == 0:
            issues.append(ValidationIssue(
                field="bullet_points",
                message="五点描述不能为空",
                severity=Severity.CRITICAL,
            ))
            return ValidationResult(is_valid=False, issues=issues, score=0)
        
        if len(bullets) > 5:
            issues.append(ValidationIssue(
                field="bullet_points",
                message=f"五点描述最多 5 条，当前 {len(bullets)} 条",
                severity=Severity.CRITICAL,
            ))
        
        # 2. 逐条检查
        for i, bullet in enumerate(bullets[:5], 1):
            # 长度检查
            if len(bullet) > 500:
                issues.append(ValidationIssue(
                    field=f"bullet_{i}",
                    message=f"第 {i} 条描述长度 {len(bullet)} 字符，超过 500 字符限制",
                    severity=Severity.CRITICAL,
                ))
            elif len(bullet) > 200:
                issues.append(ValidationIssue(
                    field=f"bullet_{i}",
                    message=f"第 {i} 条描述长度 {len(bullet)} 字符，建议 ≤ 200 字符",
                    severity=Severity.WARNING,
                ))
            
            # HTML 标签检查
            if re.search(r'<[^>]+>', bullet):
                issues.append(ValidationIssue(
                    field=f"bullet_{i}",
                    message=f"第 {i} 条描述包含 HTML 标签",
                    severity=Severity.CRITICAL,
                ))
            
            # 促销内容检查
            bullet_lower = bullet.lower()
            promo_words = ["free shipping", "sale", "promotion", "discount", "limited time"]
            found_promo = [w for w in promo_words if w in bullet_lower]
            if found_promo:
                issues.append(ValidationIssue(
                    field=f"bullet_{i}",
                    message=f"第 {i} 条描述包含促销内容: {', '.join(found_promo)}",
                    severity=Severity.CRITICAL,
                ))
        
        # 计算分数
        score = 100
        for issue in issues:
            if issue.severity == Severity.CRITICAL:
                score -= 25
            elif issue.severity == Severity.WARNING:
                score -= 10
        score = max(0, score)
        
        is_valid = not any(i.severity == Severity.CRITICAL for i in issues)
        return ValidationResult(is_valid=is_valid, issues=issues, score=score)
    
    def validate_search_terms(
        self,
        terms: str,
        title: str = ""
    ) -> ValidationResult:
        """
        校验搜索词
        
        Args:
            terms: 搜索词
            title: 标题（用于检查重复）
        
        Returns:
            校验结果
        """
        issues = []
        
        # 1. 长度检查
        byte_length = len(terms.encode('utf-8'))
        if byte_length > 250:
            issues.append(ValidationIssue(
                field="search_terms",
                message=f"搜索词长度 {byte_length} 字节，超过 250 字节限制",
                severity=Severity.CRITICAL,
            ))
        
        # 2. 分隔符检查
        if ',' in terms or '"' in terms:
            issues.append(ValidationIssue(
                field="search_terms",
                message="搜索词应使用空格分隔，不要使用逗号或引号",
                severity=Severity.WARNING,
            ))
        
        # 3. 重复词检查
        if title:
            title_words = set(title.lower().split())
            term_words = terms.lower().split()
            duplicates = [w for w in term_words if w in title_words]
            if duplicates:
                issues.append(ValidationIssue(
                    field="search_terms",
                    message=f"搜索词与标题重复: {', '.join(duplicates[:5])}",
                    severity=Severity.WARNING,
                ))
        
        # 计算分数
        score = 100
        for issue in issues:
            if issue.severity == Severity.CRITICAL:
                score -= 30
            elif issue.severity == Severity.WARNING:
                score -= 10
        score = max(0, score)
        
        is_valid = not any(i.severity == Severity.CRITICAL for i in issues)
        return ValidationResult(is_valid=is_valid, issues=issues, score=score)
    
    def validate_listing(
        self,
        title: str,
        bullets: List[str],
        search_terms: str = "",
        marketplace: str = "US"
    ) -> Dict[str, Any]:
        """
        综合校验 Listing
        
        Returns:
            综合校验结果
        """
        title_result = self.validate_title(title, marketplace)
        bullets_result = self.validate_bullet_points(bullets)
        terms_result = self.validate_search_terms(search_terms, title)
        
        all_issues = (
            title_result.issues
            + bullets_result.issues
            + terms_result.issues
        )
        
        overall_score = int(
            (title_result.score + bullets_result.score + terms_result.score) / 3
        )
        
        is_valid = (
            title_result.is_valid
            and bullets_result.is_valid
            and terms_result.is_valid
        )
        
        return {
            "is_valid": is_valid,
            "overall_score": overall_score,
            "details": {
                "title": title_result.to_dict(),
                "bullet_points": bullets_result.to_dict(),
                "search_terms": terms_result.to_dict(),
            },
            "issues": [
                {
                    "field": i.field,
                    "message": i.message,
                    "severity": i.severity.value,
                }
                for i in all_issues
            ],
        }


# 全局实例
listing_validator = AmazonListingValidator()
