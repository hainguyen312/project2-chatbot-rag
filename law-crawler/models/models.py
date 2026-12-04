from db import db
from peewee import *


class MediumTextField(TextField):
    field_type = "MEDIUMTEXT"  # TEXT của MySQL chỉ 64KB — một số điều/bảng dài hơn


class BaseModel(Model):
    class Meta:
        database = db


class PDChuDe(BaseModel):
    id = CharField(max_length=128, primary_key=True)
    ten = TextField()
    stt = IntegerField()


class PDDeMuc(BaseModel):
    id = CharField(max_length=128, primary_key=True)
    ten = TextField()
    stt = IntegerField()
    chude_id = ForeignKeyField(PDChuDe, backref="demucs")


class PDChuong(BaseModel):
    mapc = CharField(max_length=128, primary_key=True)
    ten = TextField()
    demuc_id = ForeignKeyField(PDDeMuc, backref="chuongs")
    chimuc = TextField()
    stt = IntegerField()


class PDDieu(BaseModel):
    ten = TextField()
    demuc_id = ForeignKeyField(PDDeMuc, backref="dieus")
    chuong_id = ForeignKeyField(PDChuong, backref="dieus")
    # chuong_id = ForeignKeyField(PDChuong, backref="dieus", null=True, on_delete='SET NULL')
    chude_id = ForeignKeyField(PDChuDe, backref="dieus")
    mapc = CharField(max_length=128, primary_key=True)
    noidung = MediumTextField()
    chimuc = IntegerField()
    vbqppl = TextField()
    vbqppl_link = TextField(null=True)
    stt = IntegerField()


class PDTable(BaseModel):
    dieu_id = ForeignKeyField(PDDieu, backref="tables")
    html = MediumTextField()


class PDFile(BaseModel):
    dieu_id = ForeignKeyField(PDDieu, backref="files")
    link = TextField()
    path = TextField()


class PDMucLienQuan(BaseModel):
    dieu_id1 = ForeignKeyField(PDDieu)
    dieu_id2 = ForeignKeyField(PDDieu)


class PDLink(BaseModel):
    """Mọi link trong một điều (chủ yếu tới vbpl.vn).

    loai: "nguon"     — ghi chú nguồn dưới tên điều (văn bản gốc + văn bản sửa đổi, bổ sung)
          "lienquan"  — dòng "Điều này có nội dung liên quan đến ..."
          "noidung"   — link nằm trong nội dung điều
    """
    dieu_id = ForeignKeyField(PDDieu, backref="links")
    loai = CharField(max_length=16, index=True)
    link = TextField()
    text = TextField(null=True)
    stt = IntegerField()


# db.create_tables([PDDieu, PDChuong , PDDeMuc, PDChuDe, PDTable])
db.create_tables([PDChuDe, PDDeMuc, PDChuong, PDDieu, PDTable, PDFile, PDMucLienQuan, PDLink])
