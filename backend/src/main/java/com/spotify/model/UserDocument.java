package com.spotify.model;

import lombok.Data;
import org.springframework.data.annotation.Id;
import org.springframework.data.elasticsearch.annotations.Document;
import org.springframework.data.elasticsearch.annotations.Field;
import org.springframework.data.elasticsearch.annotations.FieldType;
import org.springframework.data.elasticsearch.annotations.InnerField;
import org.springframework.data.elasticsearch.annotations.MultiField;
import org.springframework.data.elasticsearch.annotations.Setting;

/**
 * 真实 WSDM KKBox 商业流媒体订阅用户文档实体 (20 个真实字段)：
 * 与 spark_etl_process.py 显式 Mapping 保持 100% 一致，所有维度字符串字段采用
 * MultiField (text + keyword)，保证全文检索、精确过滤、聚合与排序在任意初始化顺序下完全兼容。
 */
@Data
@Document(indexName = "spotify_users")
@Setting(shards = 1, replicas = 0, settingPath = "")
public class UserDocument {

    @Id
    @Field(type = FieldType.Keyword)
    private String user_id;

    @Field(type = FieldType.Keyword)
    private String msno;

    @MultiField(
            mainField = @Field(type = FieldType.Text),
            otherFields = @InnerField(suffix = "keyword", type = FieldType.Keyword)
    )
    private String city;

    @Field(type = FieldType.Integer)
    private Integer age;

    @MultiField(
            mainField = @Field(type = FieldType.Text),
            otherFields = @InnerField(suffix = "keyword", type = FieldType.Keyword)
    )
    private String gender;

    @MultiField(
            mainField = @Field(type = FieldType.Text),
            otherFields = @InnerField(suffix = "keyword", type = FieldType.Keyword)
    )
    private String registered_via;

    @Field(type = FieldType.Keyword)
    private String signup_date;

    @Field(type = FieldType.Integer)
    private Integer tenure_days;

    @Field(type = FieldType.Integer)
    private Integer payment_plan_days;

    @MultiField(
            mainField = @Field(type = FieldType.Text),
            otherFields = @InnerField(suffix = "keyword", type = FieldType.Keyword)
    )
    private String subscription_type;

    @Field(type = FieldType.Integer)
    private Integer plan_list_price;

    @Field(type = FieldType.Integer)
    private Integer actual_amount_paid;

    @Field(type = FieldType.Integer)
    private Integer discount_amount;

    @Field(type = FieldType.Integer)
    private Integer is_auto_renew;

    @Field(type = FieldType.Integer)
    private Integer is_cancel;

    @Field(type = FieldType.Integer)
    private Integer n_prev_churns;

    @Field(type = FieldType.Integer)
    private Integer days_between_subs;

    @Field(type = FieldType.Integer)
    private Integer survival_days;

    @Field(type = FieldType.Integer)
    private Integer is_churn;

    @MultiField(
            mainField = @Field(type = FieldType.Text),
            otherFields = @InnerField(suffix = "keyword", type = FieldType.Keyword)
    )
    private String subscription_status;
}
