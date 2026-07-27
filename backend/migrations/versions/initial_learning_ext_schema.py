"""initial - 初始学习 Ext 数据库模式

生成的时间: 2026-07-27
描述: 创建所有学习系统表，兼容原有 SQLModel 结构
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'first_initial_revision'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    """升级：创建所有表"""

    # --- LearningProject 表 ---
    op.create_table(
        'le_project',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('user_id', sa.String(length=255), nullable=False, index=True),
        sa.Column('title', sa.String(length=255), nullable=False, default=''),
        sa.Column('topic', sa.String(length=255), nullable=False),
        sa.Column('background', sa.String(length=255), default=''),
        sa.Column('goal', sa.String(length=255), default=''),
        sa.Column('weekly_hours', sa.Float(), default=10.0),
        sa.Column('roadmap_json', sa.Text(), default='{}'),
        sa.Column('status', sa.String(length=50), default='active'),
        sa.Column('created_at', sa.DateTime()),
        sa.Column('updated_at', sa.DateTime()),
        sa.PrimaryKeyConstraint('id')
    )

    # --- KnowledgeNode 表 ---
    op.create_table(
        'le_knode',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('project_id', sa.Integer(), nullable=False, index=True),
        sa.Column('code', sa.String(length=255), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), default=''),
        sa.Column('stage', sa.String(length=50), default='base'),
        sa.Column('est_hours', sa.Float(), default=2.0),
        sa.Column('difficulty', sa.Integer(), default=3),
        sa.Column('mastery', sa.Float(), default=0.0),
        sa.Column('status', sa.String(length=50), default='pending'),
        sa.Column('collection_ids', sa.String(length=255), default=''),
        sa.Column('created_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- KnowledgeEdge 表 ---
    op.create_table(
        'le_kedge',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('project_id', sa.Integer(), nullable=False, index=True),
        sa.Column('source_id', sa.Integer(), nullable=False),
        sa.Column('target_id', sa.Integer(), nullable=False),
        sa.Column('relation', sa.String(length=50), default='prerequisite'),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.ForeignKeyConstraint(['source_id'], ['le_knode.id']),
        sa.ForeignKeyConstraint(['target_id'], ['le_knode.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- Task 表 ---
    op.create_table(
        'le_task',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('project_id', sa.Integer(), nullable=False, index=True),
        sa.Column('node_id', sa.Integer(), sa.ForeignKey('le_knode.id')),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), default=''),
        sa.Column('task_type', sa.String(length=50), default='practice'),
        sa.Column('status', sa.String(length=50), default='pending'),
        sa.Column('output', sa.String(length=255), default=''),
        sa.Column('created_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.ForeignKeyConstraint(['node_id'], ['le_knode.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- Quiz 表 ---
    op.create_table(
        'le_quiz',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('le_project.id')),
        sa.Column('user_id', sa.String(length=255), nullable=False, index=True),
        sa.Column('node_id', sa.Integer(), sa.ForeignKey('le_knode.id')),
        sa.Column('title', sa.String(length=255), default=''),
        sa.Column('quiz_type', sa.String(length=50), default='mixed'),
        sa.Column('scope_node_ids', sa.JSON(), default=[]),
        sa.Column('created_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.ForeignKeyConstraint(['node_id'], ['le_knode.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- QuizQuestion 表 ---
    op.create_table(
        'le_quiz_question',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('quiz_id', sa.Integer(), nullable=False, index=True),
        sa.Column('node_id', sa.Integer(), sa.ForeignKey('le_knode.id')),
        sa.Column('qtype', sa.String(length=50), nullable=False),
        sa.Column('stem', sa.Text(), nullable=False),
        sa.Column('options', sa.JSON(), default=[]),
        sa.Column('answer', sa.Text(), nullable=False),
        sa.Column('explanation', sa.Text(), default=''),
        sa.Column('difficulty', sa.Integer(), default=3),
        sa.ForeignKeyConstraint(['quiz_id'], ['le_quiz.id']),
        sa.ForeignKeyConstraint(['node_id'], ['le_knode.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- QuizAttempt 表 ---
    op.create_table(
        'le_quiz_attempt',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('question_id', sa.Integer(), nullable=False, index=True),
        sa.Column('user_id', sa.String(length=255), nullable=False, index=True),
        sa.Column('user_answer', sa.Text(), default=''),
        sa.Column('is_correct', sa.Boolean()),
        sa.Column('feedback', sa.Text(), default=''),
        sa.Column('error_type', sa.String(length=255), nullable=True),
        sa.Column('error_detail', sa.Text(), default=''),
        sa.Column('response_time_ms', sa.Integer()),
        sa.Column('attempted_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['question_id'], ['le_quiz_question.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- Note 表 ---
    op.create_table(
        'le_note',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('user_id', sa.String(length=255), default='default', index=True),
        sa.Column('node_id', sa.Integer(), nullable=False, index=True),
        sa.Column('project_id', sa.Integer(), nullable=False, index=True),
        sa.Column('content', sa.Text(), default=''),
        sa.Column('selection', sa.String(length=255), default=''),
        sa.Column('created_at', sa.DateTime()),
        sa.Column('updated_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['node_id'], ['le_knode.id']),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- Resource 表 ---
    op.create_table(
        'le_resource',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('node_id', sa.Integer(), nullable=False, index=True),
        sa.Column('project_id', sa.Integer(), nullable=False, index=True),
        sa.Column('title', sa.String(length=255), default=''),
        sa.Column('url', sa.String(length=255), default=''),
        sa.Column('rtype', sa.String(length=50), default='doc'),
        sa.Column('description', sa.Text(), default=''),
        sa.Column('preview', sa.String(length=255), default=''),
        sa.Column('source', sa.String(length=50), default='ai'),
        sa.Column('created_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['node_id'], ['le_knode.id']),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- Card 表 ---
    op.create_table(
        'le_card',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('user_id', sa.String(length=255), nullable=False, index=True),
        sa.Column('node_id', sa.Integer(), sa.ForeignKey('le_knode.id'), index=True),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('le_project.id'), index=True),
        sa.Column('front', sa.Text(), nullable=False),
        sa.Column('back', sa.Text(), nullable=False),
        sa.Column('card_type', sa.String(length=50), default='basic'),
        sa.Column('stability', sa.Float(), default=0.0),
        sa.Column('difficulty', sa.Float(), default=0.0),
        sa.Column('last_review', sa.DateTime()),
        sa.Column('next_review', sa.DateTime()),
        sa.Column('reps', sa.Integer(), default=0),
        sa.Column('step', sa.Integer(), default=0),
        sa.Column('state', sa.Integer(), default=0),
        sa.Column('due_order', sa.Integer(), default=0),
        sa.Column('suspended', sa.Boolean(), default=False),
        sa.Column('created_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['node_id'], ['le_knode.id']),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- ReviewLog 表 ---
    op.create_table(
        'le_reviewlog',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('card_id', sa.Integer(), nullable=False, index=True),
        sa.Column('user_id', sa.String(length=255), nullable=False, index=True),
        sa.Column('rating', sa.Integer(), nullable=False),
        sa.Column('state', sa.Integer(), nullable=False),
        sa.Column('stability', sa.Float(), nullable=False),
        sa.Column('difficulty', sa.Float(), nullable=False),
        sa.Column('reviewed_at', sa.DateTime(), nullable=False, index=True),
        sa.ForeignKeyConstraint(['card_id'], ['le_card.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- ProgressRecord 表 ---
    op.create_table(
        'le_progress',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('user_id', sa.String(length=255), nullable=False, index=True),
        sa.Column('project_id', sa.Integer(), nullable=False, index=True),
        sa.Column('node_id', sa.Integer(), sa.ForeignKey('le_knode.id')),
        sa.Column('metric', sa.String(length=50), nullable=False),
        sa.Column('value', sa.Float(), default=0.0),
        sa.Column('recorded_at', sa.DateTime(), nullable=False, index=True),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.ForeignKeyConstraint(['node_id'], ['le_knode.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- DailyReport 表 ---
    op.create_table(
        'le_daily_report',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('user_id', sa.String(length=255), nullable=False, index=True),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('le_project.id')),
        sa.Column('report_date', sa.DateTime(), nullable=False, index=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('study_minutes', sa.Integer(), default=0),
        sa.Column('cards_reviewed', sa.Integer(), default=0),
        sa.Column('nodes_progressed', sa.Integer(), default=0),
        sa.Column('created_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- AuditLog 表 ---
    op.create_table(
        'le_audit_log',
        sa.Column('id', sa.Integer(), nullable=False, primary_key=True),
        sa.Column('user_id', sa.String(length=255), default='default', index=True),
        sa.Column('project_id', sa.Integer(), sa.ForeignKey('le_project.id')),
        sa.Column('node_id', sa.Integer(), sa.ForeignKey('le_knode.id')),
        sa.Column('audit_type', sa.String(length=50), nullable=False),
        sa.Column('score', sa.Float()),
        sa.Column('summary', sa.String(length=255), default=''),
        sa.Column('full_report', sa.Text(), default=''),
        sa.Column('created_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['project_id'], ['le_project.id']),
        sa.ForeignKeyConstraint(['node_id'], ['le_knode.id']),
        sa.PrimaryKeyConstraint('id')
    )

    # --- 为常用查询字段添加索引 ---
    op.create_index('idx_project_user', 'le_project', ['user_id'])
    op.create_index('idx_project_status', 'le_project', ['status'])
    op.create_index('idx_knode_stage', 'le_knode', ['stage'])
    op.create_index('idx_knode_status', 'le_knode', ['status'])
    op.create_index('idx_kedge_unique_source_target', 'le_kedge', ['source_id', 'target_id', 'project_id'], unique=True)
    op.create_index('idx_task_status', 'le_task', ['status'])
    op.create_index('idx_quiz_type', 'le_quiz', ['quiz_type'])
    op.create_index('idx_quiz_user', 'le_quiz', ['user_id'])
    op.create_index('idx_qtype_qtype', 'le_quiz_question', ['qtype'])
    op.create_index('idx_qtype_quiz', 'le_quiz_question', ['quiz_id'])
    op.create_index('idx_attempt_user', 'le_quiz_attempt', ['user_id'])
    op.create_index('idx_attempt_question', 'le_quiz_attempt', ['question_id'])
    op.create_index('idx_note_user', 'le_note', ['user_id'])
    op.create_index('idx_note_node', 'le_note', ['node_id'])
    op.create_index('idx_resource_rtype', 'le_resource', ['rtype'])
    op.create_index('idx_card_user', 'le_card', ['user_id'])
    op.create_index('idx_card_state', 'le_card', ['state'])
    op.create_index('idx_card_next_review', 'le_card', ['next_review'])
    op.create_index('idx_card_suspended', 'le_card', ['suspended'])
    op.create_index('idx_reviewlog_date', 'le_reviewlog', ['reviewed_at'])
    op.create_index('idx_progress_recorded', 'le_progress', ['recorded_at'])
    op.create_index('idx_progress_metric', 'le_progress', ['metric'])
    op.create_index('idx_dailyreport_date', 'le_daily_report', ['report_date'])
    op.create_index('idx_dailyreport_user', 'le_daily_report', ['user_id'])


def downgrade():
    """降级：删除所有表（按外键依赖顺序倒序）"""
    op.drop_table('le_daily_report')
    op.drop_table('le_audit_log')
    op.drop_table('le_progress')
    op.drop_table('le_reviewlog')
    op.drop_table('le_card')
    op.drop_table('le_resource')
    op.drop_table('le_note')
    op.drop_table('le_quiz_attempt')
    op.drop_table('le_quiz_question')
    op.drop_table('le_quiz')
    op.drop_table('le_task')
    op.drop_table('le_kedge')
    op.drop_table('le_knode')
    op.drop_table('le_project')
