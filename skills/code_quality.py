"""
Code Quality Assessment Skill

Analyzes codebase quality, technical debt, maintainability metrics,
and provides actionable recommendations for improvement.

Author: Engineering Management Tools Team
Created: 2024-12-09
Security Level: INTERNAL - Handles code analysis results

Dependencies:
- ast: Python abstract syntax tree analysis
- radon: Code complexity analysis
- GitPython: Version control analysis

Security Notes:
- Code content is not logged in detail
- Analysis focuses on metrics, not business logic
- Results include security considerations
"""

import ast
import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import json
import logging

from core.skill_base import (
    SkillBase, SkillResult, SkillError, ExecutionContext,
    SkillCategory, SecurityLevel
)

logger = logging.getLogger(__name__)


class CodeQualityAssessment(SkillBase):
    """
    Skill for comprehensive code quality analysis and technical debt assessment.

    Analyzes code complexity, maintainability, test coverage, and provides
    prioritized recommendations for code quality improvements.
    """

    _default_name = "code_quality"
    _default_category = SkillCategory.CODE_QUALITY

    def __init__(self, name: str, category: SkillCategory, security_level: SecurityLevel = SecurityLevel.INTERNAL):
        super().__init__(name, category, security_level)

    @property
    def description(self) -> str:
        return (
            "Analyzes codebase quality including complexity metrics, technical debt, "
            "maintainability scores, and provides prioritized improvement recommendations."
        )

    @property
    def required_permissions(self) -> List[str]:
        return [
            "read_codebase",
            "execute_quality_analysis",
            "view_technical_debt_metrics"
        ]

    @property
    def required_integrations(self) -> List[str]:
        return ["git"]  # Core requirement for code analysis

    def validate_inputs(self, **kwargs) -> Dict[str, Any]:
        """Validate code quality analysis parameters."""

        # Required parameters
        repo_path = kwargs.get("repo_path")
        if not repo_path:
            raise SkillError(
                "Repository path must be specified",
                self.name,
                self.category,
                "INVALID_PARAMETERS"
            )

        # Validate repository path exists
        if not os.path.exists(repo_path):
            raise SkillError(
                f"Repository path does not exist: {repo_path}",
                self.name,
                self.category,
                "INVALID_REPOSITORY"
            )

        # Language support validation
        languages = kwargs.get("languages", ["python"])
        supported_languages = ["python", "javascript", "typescript", "java"]
        invalid_languages = [lang for lang in languages if lang not in supported_languages]

        if invalid_languages:
            raise SkillError(
                f"Unsupported languages: {invalid_languages}. Supported: {supported_languages}",
                self.name,
                self.category,
                "UNSUPPORTED_LANGUAGE"
            )

        return {
            "repo_path": repo_path,
            "languages": languages,
            "include_tests": kwargs.get("include_tests", True),
            "analyze_complexity": kwargs.get("analyze_complexity", True),
            "analyze_duplication": kwargs.get("analyze_duplication", True),
            "generate_recommendations": kwargs.get("generate_recommendations", True),
            "severity_threshold": kwargs.get("severity_threshold", "medium"),
            "exclude_patterns": kwargs.get("exclude_patterns", [])
        }

    async def execute(self, context: ExecutionContext, **kwargs) -> SkillResult:
        """
        Execute code quality assessment.

        Args:
            context: Execution context
            repo_path: Path to repository to analyze
            languages: List of programming languages to analyze
            include_tests: Include test files in analysis
            analyze_complexity: Include complexity analysis
            analyze_duplication: Include code duplication analysis
            generate_recommendations: Generate improvement recommendations
            severity_threshold: Minimum severity for issues (low/medium/high)
            exclude_patterns: File patterns to exclude from analysis

        Returns:
            SkillResult with code quality metrics and recommendations
        """
        start_time = datetime.utcnow()

        try:
            # Extract validated parameters
            repo_path = kwargs["repo_path"]
            languages = kwargs["languages"]
            include_tests = kwargs["include_tests"]
            analyze_complexity = kwargs["analyze_complexity"]
            analyze_duplication = kwargs["analyze_duplication"]
            generate_recommendations = kwargs["generate_recommendations"]
            severity_threshold = kwargs["severity_threshold"]
            exclude_patterns = kwargs["exclude_patterns"]

            self.logger.info(f"Starting code quality analysis for: {repo_path}")

            # Discover and analyze source files
            source_files = await self._discover_source_files(
                repo_path, languages, include_tests, exclude_patterns
            )

            if not source_files:
                raise SkillError(
                    "No source files found for analysis",
                    self.name,
                    self.category,
                    "NO_SOURCE_FILES"
                )

            # Perform quality analysis
            quality_metrics = {}

            # Basic file and size metrics
            basic_metrics = await self._analyze_basic_metrics(source_files)
            quality_metrics["basic"] = basic_metrics

            # Complexity analysis
            if analyze_complexity:
                complexity_metrics = await self._analyze_complexity(source_files, languages)
                quality_metrics["complexity"] = complexity_metrics

            # Code duplication analysis
            if analyze_duplication:
                duplication_metrics = await self._analyze_duplication(source_files)
                quality_metrics["duplication"] = duplication_metrics

            # Maintainability analysis
            maintainability_metrics = await self._analyze_maintainability(source_files, languages)
            quality_metrics["maintainability"] = maintainability_metrics

            # Security analysis (basic patterns)
            security_metrics = await self._analyze_security_patterns(source_files, languages)
            quality_metrics["security"] = security_metrics

            # Test coverage analysis (if tests included)
            coverage_metrics = None
            if include_tests:
                coverage_metrics = await self._analyze_test_coverage(repo_path, languages)
                quality_metrics["coverage"] = coverage_metrics

            # Calculate overall quality score
            overall_score = self._calculate_quality_score(quality_metrics)

            # Generate insights and recommendations
            insights = self._generate_insights(quality_metrics, overall_score)
            recommendations = []

            if generate_recommendations:
                recommendations = self._generate_recommendations(
                    quality_metrics, severity_threshold
                )

            # Prepare result data
            result_data = {
                "repository_path": repo_path,
                "analysis_summary": {
                    "files_analyzed": len(source_files),
                    "languages": languages,
                    "lines_of_code": basic_metrics.get("total_lines", 0),
                    "overall_quality_score": overall_score,
                    "analysis_timestamp": datetime.utcnow().isoformat()
                },
                "quality_metrics": quality_metrics,
                "file_details": await self._get_file_details(source_files[:10])  # Top 10 files
            }

            return SkillResult(
                skill_name=self.name,
                category=self.category,
                success=True,
                data=result_data,
                insights=insights,
                recommendations=recommendations,
                metadata={
                    "analysis_duration_seconds": (datetime.utcnow() - start_time).total_seconds(),
                    "files_analyzed": len(source_files),
                    "languages_analyzed": languages,
                    "quality_score": overall_score
                },
                security_level=self.security_level
            )

        except Exception as e:
            self.logger.error(f"Code quality analysis failed: {str(e)}")
            raise SkillError(
                f"Failed to analyze code quality: {str(e)}",
                self.name,
                self.category,
                "ANALYSIS_FAILED"
            )

    async def _discover_source_files(
        self,
        repo_path: str,
        languages: List[str],
        include_tests: bool,
        exclude_patterns: List[str]
    ) -> List[str]:
        """Discover source files for analysis."""

        # Language to file extension mapping
        extensions = {
            "python": [".py"],
            "javascript": [".js", ".jsx"],
            "typescript": [".ts", ".tsx"],
            "java": [".java"]
        }

        # Get all relevant extensions
        target_extensions = []
        for lang in languages:
            target_extensions.extend(extensions.get(lang, []))

        source_files = []
        repo_path_obj = Path(repo_path)

        for ext in target_extensions:
            files = list(repo_path_obj.rglob(f"*{ext}"))

            for file_path in files:
                file_str = str(file_path)

                # Skip excluded patterns
                if any(pattern in file_str for pattern in exclude_patterns):
                    continue

                # Skip common directories
                if any(dir_name in file_str for dir_name in ['.git', 'node_modules', '__pycache__', '.pytest_cache']):
                    continue

                # Handle test file inclusion
                if not include_tests and self._is_test_file(file_str):
                    continue

                source_files.append(file_str)

        return source_files

    def _is_test_file(self, file_path: str) -> bool:
        """Check if file is a test file."""
        test_indicators = ['test_', '_test.', '/test/', '/tests/', '.test.', '.spec.', 'spec_']
        return any(indicator in file_path.lower() for indicator in test_indicators)

    async def _analyze_basic_metrics(self, source_files: List[str]) -> Dict[str, Any]:
        """Analyze basic code metrics."""

        total_lines = 0
        total_files = len(source_files)
        lines_by_file = {}
        large_files = []

        for file_path in source_files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = len(f.readlines())
                    total_lines += lines
                    lines_by_file[file_path] = lines

                    # Flag large files (>500 lines)
                    if lines > 500:
                        large_files.append({
                            "file": file_path,
                            "lines": lines
                        })

            except Exception as e:
                self.logger.warning(f"Could not read file {file_path}: {e}")
                continue

        # Calculate averages
        avg_lines_per_file = total_lines / total_files if total_files > 0 else 0

        return {
            "total_files": total_files,
            "total_lines": total_lines,
            "average_lines_per_file": round(avg_lines_per_file, 2),
            "large_files_count": len(large_files),
            "large_files": large_files[:10],  # Top 10 largest
            "lines_distribution": {
                "min": min(lines_by_file.values()) if lines_by_file else 0,
                "max": max(lines_by_file.values()) if lines_by_file else 0,
                "median": sorted(lines_by_file.values())[len(lines_by_file) // 2] if lines_by_file else 0
            }
        }

    async def _analyze_complexity(self, source_files: List[str], languages: List[str]) -> Dict[str, Any]:
        """Analyze code complexity metrics."""

        complexity_results = {
            "cyclomatic_complexity": {
                "total": 0,
                "average": 0,
                "high_complexity_functions": []
            },
            "function_analysis": {
                "total_functions": 0,
                "average_function_length": 0,
                "long_functions": []
            }
        }

        total_complexity = 0
        function_count = 0
        function_lengths = []
        high_complexity_functions = []
        long_functions = []

        for file_path in source_files:
            if not any(file_path.endswith(ext) for ext in ['.py']):
                continue  # Currently only Python complexity analysis

            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    source_code = f.read()

                # Parse AST for Python files
                tree = ast.parse(source_code)

                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        function_count += 1

                        # Calculate function length
                        func_lines = node.end_lineno - node.lineno + 1
                        function_lengths.append(func_lines)

                        # Flag long functions (>20 lines as per CLAUDE.md)
                        if func_lines > 20:
                            long_functions.append({
                                "file": file_path,
                                "function": node.name,
                                "lines": func_lines
                            })

                        # Basic complexity estimation (simplified)
                        complexity = self._estimate_complexity(node)
                        total_complexity += complexity

                        # Flag high complexity functions
                        if complexity > 10:
                            high_complexity_functions.append({
                                "file": file_path,
                                "function": node.name,
                                "complexity": complexity
                            })

            except Exception as e:
                self.logger.warning(f"Could not analyze complexity for {file_path}: {e}")
                continue

        # Calculate averages
        avg_complexity = total_complexity / function_count if function_count > 0 else 0
        avg_function_length = sum(function_lengths) / len(function_lengths) if function_lengths else 0

        complexity_results["cyclomatic_complexity"]["total"] = total_complexity
        complexity_results["cyclomatic_complexity"]["average"] = round(avg_complexity, 2)
        complexity_results["cyclomatic_complexity"]["high_complexity_functions"] = high_complexity_functions[:10]

        complexity_results["function_analysis"]["total_functions"] = function_count
        complexity_results["function_analysis"]["average_function_length"] = round(avg_function_length, 2)
        complexity_results["function_analysis"]["long_functions"] = long_functions[:10]

        return complexity_results

    def _estimate_complexity(self, node: ast.AST) -> int:
        """Estimate cyclomatic complexity for an AST node."""
        complexity = 1  # Base complexity

        for child in ast.walk(node):
            # Add complexity for decision points
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, (ast.And, ast.Or)):
                complexity += 1

        return complexity

    async def _analyze_duplication(self, source_files: List[str]) -> Dict[str, Any]:
        """Analyze code duplication patterns."""

        # Simple duplication analysis based on line similarity
        duplication_results = {
            "duplicate_lines": 0,
            "duplication_percentage": 0.0,
            "duplicate_blocks": []
        }

        # This is a simplified implementation
        # In production, you would use tools like jscpd or similar
        line_hashes = {}
        duplicate_lines = 0
        total_lines = 0
        duplicate_blocks = []

        for file_path in source_files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    total_lines += len(lines)

                    for i, line in enumerate(lines):
                        # Normalize line (remove whitespace and comments)
                        normalized = line.strip()
                        if not normalized or normalized.startswith('#') or normalized.startswith('//'):
                            continue

                        line_hash = hash(normalized)

                        if line_hash in line_hashes:
                            duplicate_lines += 1
                            # Track duplicate block
                            existing_file, existing_line = line_hashes[line_hash]
                            duplicate_blocks.append({
                                "original_file": existing_file,
                                "original_line": existing_line,
                                "duplicate_file": file_path,
                                "duplicate_line": i + 1,
                                "content": normalized[:100]  # First 100 chars
                            })
                        else:
                            line_hashes[line_hash] = (file_path, i + 1)

            except Exception as e:
                self.logger.warning(f"Could not analyze duplication for {file_path}: {e}")
                continue

        duplication_percentage = (duplicate_lines / total_lines * 100) if total_lines > 0 else 0

        duplication_results["duplicate_lines"] = duplicate_lines
        duplication_results["duplication_percentage"] = round(duplication_percentage, 2)
        duplication_results["duplicate_blocks"] = duplicate_blocks[:20]  # Top 20 duplicates

        return duplication_results

    async def _analyze_maintainability(self, source_files: List[str], languages: List[str]) -> Dict[str, Any]:
        """Analyze code maintainability metrics."""

        maintainability_results = {
            "maintainability_index": 0,
            "documentation_coverage": 0,
            "naming_quality": 0,
            "structure_quality": 0
        }

        total_functions = 0
        documented_functions = 0
        good_names = 0
        total_names = 0

        for file_path in source_files:
            if not file_path.endswith('.py'):
                continue  # Currently Python-focused

            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    source_code = f.read()

                tree = ast.parse(source_code)

                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        total_functions += 1

                        # Check for docstring
                        if (ast.get_docstring(node) is not None and
                            len(ast.get_docstring(node).strip()) > 10):
                            documented_functions += 1

                        # Analyze function name quality
                        total_names += 1
                        if self._is_good_name(node.name):
                            good_names += 1

                    elif isinstance(node, ast.ClassDef):
                        total_names += 1
                        if self._is_good_name(node.name, is_class=True):
                            good_names += 1

            except Exception as e:
                self.logger.warning(f"Could not analyze maintainability for {file_path}: {e}")
                continue

        # Calculate metrics
        doc_coverage = (documented_functions / total_functions * 100) if total_functions > 0 else 0
        naming_quality = (good_names / total_names * 100) if total_names > 0 else 0

        # Simple maintainability index (0-100 scale)
        maintainability_index = (doc_coverage + naming_quality) / 2

        maintainability_results["maintainability_index"] = round(maintainability_index, 2)
        maintainability_results["documentation_coverage"] = round(doc_coverage, 2)
        maintainability_results["naming_quality"] = round(naming_quality, 2)
        maintainability_results["structure_quality"] = 75  # Placeholder for structure analysis

        return maintainability_results

    def _is_good_name(self, name: str, is_class: bool = False) -> bool:
        """Check if a name follows good naming conventions."""
        if is_class:
            # Classes should be PascalCase
            return name[0].isupper() and '_' not in name and len(name) > 2
        else:
            # Functions should be snake_case and descriptive
            return (name.islower() and
                    len(name) > 3 and
                    not name.startswith('_') and
                    name not in ['func', 'method', 'test', 'tmp'])

    async def _analyze_security_patterns(self, source_files: List[str], languages: List[str]) -> Dict[str, Any]:
        """Analyze basic security patterns and anti-patterns."""

        security_results = {
            "security_score": 100,
            "issues": [],
            "recommendations": []
        }

        security_issues = []

        # Security patterns to detect
        security_patterns = {
            "hardcoded_passwords": [
                "password", "secret", "api_key", "token", "credential"
            ],
            "sql_injection": [
                "execute(", "SELECT * FROM", "DROP TABLE", "DELETE FROM"
            ],
            "unsafe_functions": [
                "eval(", "exec(", "system(", "shell_exec"
            ]
        }

        for file_path in source_files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read().lower()

                    # Check for security anti-patterns
                    for pattern_type, patterns in security_patterns.items():
                        for pattern in patterns:
                            if pattern in content:
                                security_issues.append({
                                    "file": file_path,
                                    "type": pattern_type,
                                    "pattern": pattern,
                                    "severity": "high" if pattern_type == "hardcoded_passwords" else "medium"
                                })

            except Exception as e:
                self.logger.warning(f"Could not analyze security for {file_path}: {e}")
                continue

        # Calculate security score
        high_severity_issues = sum(1 for issue in security_issues if issue["severity"] == "high")
        medium_severity_issues = sum(1 for issue in security_issues if issue["severity"] == "medium")

        security_score = max(0, 100 - (high_severity_issues * 20) - (medium_severity_issues * 10))

        security_results["security_score"] = security_score
        security_results["issues"] = security_issues[:10]  # Top 10 issues

        return security_results

    async def _analyze_test_coverage(self, repo_path: str, languages: List[str]) -> Dict[str, Any]:
        """Analyze test coverage metrics."""

        coverage_results = {
            "estimated_coverage": 0,
            "test_files_count": 0,
            "source_files_count": 0,
            "test_to_source_ratio": 0
        }

        # Count test and source files
        repo_path_obj = Path(repo_path)

        test_files = 0
        source_files = 0

        for lang in languages:
            if lang == "python":
                all_py_files = list(repo_path_obj.rglob("*.py"))
                for py_file in all_py_files:
                    if self._is_test_file(str(py_file)):
                        test_files += 1
                    else:
                        source_files += 1

        # Simple coverage estimation based on test-to-source ratio
        test_ratio = test_files / source_files if source_files > 0 else 0
        estimated_coverage = min(100, test_ratio * 100)

        coverage_results["estimated_coverage"] = round(estimated_coverage, 2)
        coverage_results["test_files_count"] = test_files
        coverage_results["source_files_count"] = source_files
        coverage_results["test_to_source_ratio"] = round(test_ratio, 2)

        return coverage_results

    def _calculate_quality_score(self, quality_metrics: Dict[str, Any]) -> int:
        """Calculate overall quality score (0-100)."""

        score = 100

        # Complexity penalties
        complexity = quality_metrics.get("complexity", {})
        avg_complexity = complexity.get("cyclomatic_complexity", {}).get("average", 0)
        if avg_complexity > 10:
            score -= 20
        elif avg_complexity > 5:
            score -= 10

        # Function length penalties (per CLAUDE.md requirements)
        long_functions = len(complexity.get("function_analysis", {}).get("long_functions", []))
        if long_functions > 5:
            score -= 15
        elif long_functions > 0:
            score -= 5

        # Documentation penalties
        maintainability = quality_metrics.get("maintainability", {})
        doc_coverage = maintainability.get("documentation_coverage", 0)
        if doc_coverage < 50:
            score -= 20
        elif doc_coverage < 80:
            score -= 10

        # Duplication penalties
        duplication = quality_metrics.get("duplication", {})
        duplication_pct = duplication.get("duplication_percentage", 0)
        if duplication_pct > 15:
            score -= 15
        elif duplication_pct > 5:
            score -= 5

        # Security penalties
        security = quality_metrics.get("security", {})
        security_score = security.get("security_score", 100)
        score = score * (security_score / 100)

        return max(0, int(score))

    def _generate_insights(self, quality_metrics: Dict[str, Any], overall_score: int) -> List[str]:
        """Generate insights from quality analysis."""

        insights = []

        # Overall quality assessment
        if overall_score >= 90:
            insights.append(f"Excellent code quality (score: {overall_score}/100) - well-maintained codebase")
        elif overall_score >= 70:
            insights.append(f"Good code quality (score: {overall_score}/100) with some areas for improvement")
        elif overall_score >= 50:
            insights.append(f"Moderate code quality (score: {overall_score}/100) - requires attention")
        else:
            insights.append(f"Poor code quality (score: {overall_score}/100) - immediate action required")

        # Complexity insights
        complexity = quality_metrics.get("complexity", {})
        avg_complexity = complexity.get("cyclomatic_complexity", {}).get("average", 0)
        if avg_complexity > 7:
            insights.append(f"High average complexity ({avg_complexity:.1f}) indicates need for refactoring")

        # Function length insights (CLAUDE.md compliance)
        long_functions = complexity.get("function_analysis", {}).get("long_functions", [])
        if len(long_functions) > 0:
            insights.append(f"Found {len(long_functions)} functions exceeding 20-line limit (CLAUDE.md requirement)")

        # Documentation insights
        maintainability = quality_metrics.get("maintainability", {})
        doc_coverage = maintainability.get("documentation_coverage", 0)
        if doc_coverage < 60:
            insights.append(f"Low documentation coverage ({doc_coverage:.1f}%) may impact maintainability")

        # Duplication insights
        duplication = quality_metrics.get("duplication", {})
        dup_percentage = duplication.get("duplication_percentage", 0)
        if dup_percentage > 10:
            insights.append(f"High code duplication ({dup_percentage:.1f}%) suggests refactoring opportunities")

        # Security insights
        security = quality_metrics.get("security", {})
        security_issues = security.get("issues", [])
        if security_issues:
            high_severity = sum(1 for issue in security_issues if issue["severity"] == "high")
            if high_severity > 0:
                insights.append(f"Found {high_severity} high-severity security issues requiring immediate attention")

        return insights

    def _generate_recommendations(self, quality_metrics: Dict[str, Any], severity_threshold: str) -> List[str]:
        """Generate prioritized recommendations for improvement."""

        recommendations = []

        # Function length recommendations (CLAUDE.md compliance)
        complexity = quality_metrics.get("complexity", {})
        long_functions = complexity.get("function_analysis", {}).get("long_functions", [])
        if long_functions:
            recommendations.append(
                f"CRITICAL: Refactor {len(long_functions)} functions exceeding 20-line limit "
                "to comply with CLAUDE.md requirements"
            )

        # Security recommendations
        security = quality_metrics.get("security", {})
        security_issues = security.get("issues", [])
        high_security = [issue for issue in security_issues if issue["severity"] == "high"]
        if high_security:
            recommendations.append(
                f"URGENT: Address {len(high_security)} high-severity security issues "
                "including potential credential exposure"
            )

        # Complexity recommendations
        high_complexity = complexity.get("cyclomatic_complexity", {}).get("high_complexity_functions", [])
        if high_complexity:
            recommendations.append(
                f"Refactor {len(high_complexity)} high-complexity functions to improve maintainability"
            )

        # Documentation recommendations
        maintainability = quality_metrics.get("maintainability", {})
        doc_coverage = maintainability.get("documentation_coverage", 0)
        if doc_coverage < 70:
            recommendations.append(
                f"Improve documentation coverage from {doc_coverage:.1f}% to at least 80% "
                "with security notes as per CLAUDE.md"
            )

        # Duplication recommendations
        duplication = quality_metrics.get("duplication", {})
        dup_percentage = duplication.get("duplication_percentage", 0)
        if dup_percentage > 5:
            recommendations.append(
                f"Reduce code duplication from {dup_percentage:.1f}% through refactoring and abstraction"
            )

        # Test coverage recommendations
        coverage = quality_metrics.get("coverage", {})
        if coverage:
            test_coverage = coverage.get("estimated_coverage", 0)
            if test_coverage < 60:
                recommendations.append(
                    f"Improve test coverage from {test_coverage:.1f}% to at least 80% for production code"
                )

        # General recommendations
        if not recommendations:
            recommendations.append("Code quality is good - maintain current practices and monitor trends")

        return recommendations

    async def _get_file_details(self, files: List[str]) -> List[Dict[str, Any]]:
        """Get detailed information for top files."""

        file_details = []

        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    total_lines = len(lines)
                    non_empty_lines = sum(1 for line in lines if line.strip())

                file_details.append({
                    "file": file_path,
                    "lines": total_lines,
                    "non_empty_lines": non_empty_lines,
                    "file_size_kb": round(os.path.getsize(file_path) / 1024, 2)
                })

            except Exception as e:
                self.logger.warning(f"Could not get details for {file_path}: {e}")
                continue

        return file_details

    def _get_parameter_schema(self) -> Dict[str, Any]:
        """Get parameter schema for this skill."""
        return {
            "type": "object",
            "properties": {
                "repo_path": {
                    "type": "string",
                    "description": "Path to repository to analyze"
                },
                "languages": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["python", "javascript", "typescript", "java"]},
                    "default": ["python"],
                    "description": "Programming languages to analyze"
                },
                "include_tests": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include test files in analysis"
                },
                "analyze_complexity": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include complexity analysis"
                },
                "analyze_duplication": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include code duplication analysis"
                },
                "generate_recommendations": {
                    "type": "boolean",
                    "default": True,
                    "description": "Generate improvement recommendations"
                },
                "severity_threshold": {
                    "type": "string",
                    "enum": ["low", "medium", "high"],
                    "default": "medium",
                    "description": "Minimum severity threshold for reporting issues"
                },
                "exclude_patterns": {
                    "type": "array",
                    "items": {"type": "string"},
                    "default": [],
                    "description": "File patterns to exclude from analysis"
                }
            },
            "required": ["repo_path"]
        }